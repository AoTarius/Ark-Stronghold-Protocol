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
