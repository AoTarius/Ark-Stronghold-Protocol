"""Offline tests. Never invoke SSH, uv, or the real service manager."""
import io
import sqlite3
import tarfile
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch, Mock

import cli
import server


@patch.object(server, "SITE", "192.0.2.1")
class HealthCheckTest(unittest.TestCase):
    @patch("server.sp.check_output")
    def test_https_verifies_public_identity_on_loopback(self, output):
        output.return_value = b"index\n\n200\n"
        self.assertEqual(server.fetch(443, "/"), b"index\n")
        cmd = output.call_args.args[0]
        self.assertEqual(cmd[-1], "https://192.0.2.1/")
        self.assertIn("192.0.2.1:443:127.0.0.1:443", cmd)
        self.assertTrue(set(cmd).isdisjoint({"-k", "--insecure", "--location", "-L"}))

    @patch("server.sp.check_output")
    def test_http_requires_exact_redirect_including_query(self, output):
        path = "/builds/1?from=check"
        url = "https://192.0.2.1" + path
        for reply in (b"\n200\n", b"\n308\nhttps://192.0.2.1/builds/1", b"\n308\nhttps://other.test/"):
            output.return_value = reply
            with self.assertRaises(RuntimeError):
                server.fetch(80, path, expected=308, redirect=url)
        output.return_value = b"\n308\n" + url.encode()
        server.fetch(80, path, expected=308, redirect=url)
        self.assertEqual(output.call_args.args[0][-1], "http://192.0.2.1" + path)

    @patch("server.sp.check_output", return_value=b"ok\n200\n")
    def test_backend_and_preview_still_use_local_http(self, output):
        for port in (8000, 18081):
            server.fetch(port, "/admin/")
            self.assertEqual(output.call_args.args[0][-1], f"http://127.0.0.1:{port}/admin/")

    @patch("server.fetch")
    def test_management_and_docs_blocked_on_both_ports(self, fetch):
        fetch.side_effect = lambda port, path, **kw: (
            b'{"covenants":[],"strategies":[]}' if path == "/api/planner/options" else b"home")
        with tempfile.TemporaryDirectory() as folder:
            release = Path(folder)
            (release / "frontend/dist").mkdir(parents=True)
            (release / "frontend/dist/index.html").write_bytes(b"home")
            server.check_nginx(release)
        for port in (80, 443):
            for path in ("/admin/", "/api/admin", "/docs", "/redoc", "/openapi.json"):
                fetch.assert_any_call(port, path, expected=404)


class DeploymentTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = root = Path(temp.name).resolve()
        shared = root / "shared"
        db = shared / "data/database/stronghold.db"
        paths = patch.multiple(server, ROOT=root, CURRENT=root / "current", SHARED=shared, DB=db)
        paths.start()
        self.addCleanup(paths.stop)
        (root / "logs").mkdir()
        (shared / "assets").mkdir(parents=True)
        db.parent.mkdir(parents=True)
        with closing(sqlite3.connect(db)) as c:
            c.executescript("PRAGMA user_version=1; CREATE TABLE sample(id); INSERT INTO sample VALUES(42);")
        self.old = root / "releases/v1.0.0"
        self.new = root / "releases/v1.0.1"
        self.program(self.old)
        for name in ["assets", "data"]:
            (self.old / name).symlink_to("../../shared/" + name)
        (self.old / "VERSION").write_text("v1.0.0")
        server.CURRENT.symlink_to("releases/v1.0.0")
        work = root / "work"
        self.program(work)
        for name in ("data/database/stronghold.db", "backend/.env", "backend/.venv/private.py"):
            path = work / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text("private")
        self.archive = root / "bundle.tar.gz"
        cli.bundle(work, self.archive)
        for target in ("check", "preview", "sp.run"):
            mock = patch("server." + target)
            setattr(self, target.split(".")[-1], mock.start())
            self.addCleanup(mock.stop)
        self.run.side_effect = self.fake_run

    def program(self, root):
        for item in ("frontend/dist/index.html", "admin/dist/index.html", "backend/.venv/bin/uvicorn",
                     "backend/migrations/001_initial.sql", "backend/app/main.py"):
            path = root / item
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("example")

    def fake_run(self, cmd, **kwargs):
        if cmd[1] == "sync":
            exe = kwargs["cwd"] / ".venv/bin/uvicorn"
            exe.parent.mkdir(parents=True)
            exe.write_text("uvicorn")
        else:
            self.assertEqual(cmd, ["sudo", "-n", "systemctl", "restart", "ark-stronghold"])

    def deploy(self):
        with self.archive.open("rb") as stream, patch("server.sys.stdin", Mock(buffer=stream)):
            server.main("deploy", "v1.0.1", "a" * 40)

    def test_bundle(self):
        with tarfile.open(self.archive) as tar:
            self.assertEqual(set(tar.getnames()), {"frontend/dist/index.html", "admin/dist/index.html",
                "backend/migrations/001_initial.sql", "backend/app/main.py"})

    def test_release_and_rollback(self):
        self.deploy()
        self.assertEqual(server.CURRENT.resolve(), self.new)
        self.assertTrue((self.new / "data/database/stronghold.db").samefile(server.DB))
        server.main("rollback", "v1.0.0", "")
        self.assertEqual(server.CURRENT.resolve(), self.old)
        with self.assertRaisesRegex(RuntimeError, "版本已存在"):
            self.deploy()
        backups = list(server.DB.parents[1].glob("backups/*.db"))
        self.assertEqual(len(backups), 2)
        with closing(sqlite3.connect(backups[0])) as c:
            self.assertEqual(c.execute("select * from sample").fetchall(), [(42,)])

    def test_schema_change_refused(self):
        (self.old / "backend/migrations/001_initial.sql").write_text("changed")
        with self.assertRaisesRegex(RuntimeError, "迁移"):
            self.deploy()
        self.assertEqual(server.CURRENT.resolve(), self.old)
        self.preview.assert_not_called()

    def test_preview_failure(self):
        self.preview.side_effect = RuntimeError("preview failed")
        with self.assertRaisesRegex(RuntimeError, "preview failed"):
            self.deploy()
        self.assertEqual(server.CURRENT.resolve(), self.old)
        self.assertFalse(self.new.exists())

    def test_failed_restart_check_recovers(self):
        self.check.side_effect = [None, RuntimeError("unhealthy"), None]
        with self.assertRaisesRegex(RuntimeError, "unhealthy"):
            self.deploy()
        self.assertEqual(server.CURRENT.resolve(), self.old)
        self.assertEqual(self.run.call_count, 3)


if __name__ == "__main__":
    unittest.main()
