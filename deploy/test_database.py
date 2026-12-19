"""Use private SQLite fixtures. No live SSH or systemd commands."""
import hashlib
import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch, call

import cli
import server


class DatabaseSyncTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        shared = root / "shared"
        db = shared / "data/database/stronghold.db"
        db.parent.mkdir(parents=True)
        (root / "logs").mkdir()
        self.release = root / "v1.0.1"
        self.release.mkdir()
        (self.release / "data").symlink_to(shared / "data")
        self.local = root / "local.db"
        for path, value in ((db, "online"), (self.local, "local")):
            with closing(sqlite3.connect(path)) as conn, conn:
                conn.execute("PRAGMA user_version=7")
                for table in server.TABLES:
                    conn.execute(f"CREATE TABLE {table} (name TEXT, is_enabled INTEGER)")
                conn.execute("INSERT INTO builds VALUES (?,1)", (value,))
                conn.execute("INSERT INTO admins VALUES (?,1)", (value,))
        paths = patch.multiple(server, ROOT=root, SHARED=shared, DB=db)
        paths.start()
        self.addCleanup(paths.stop)
        for obj, name in ((server, "service"), (server, "check"), (cli, "remote")):
            mock = patch.object(obj, name)
            setattr(self, name, mock.start())
            self.addCleanup(mock.stop)
        self.remote.return_value = json.dumps(server.db_report(db))
        quiet = redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def replace(self, invalid=False):
        data = self.local.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        server.replace_database(self.release, digest, io.BytesIO(data[:-1] if invalid else data))

    def value(self, db):
        with server.database(db) as conn:
            return conn.execute("SELECT name FROM builds").fetchone()[0]

    def test_dry_run_sends_only_report_request(self):
        with patch("sys.argv", ["cli.py", "database", "--dry-run"]), patch.object(cli, "ROOT", server.SHARED):
            cli.main()
        self.remote.assert_called_once_with("database-report", capture=True)
        self.service.assert_not_called()

    def test_cancel(self):
        with patch("sys.stdin.isatty", return_value=True), patch("builtins.input", return_value="no"):
            with self.assertRaises(SystemExit):
                cli.sync_database(self.local, False)
        self.remote.assert_called_once_with("database-report", capture=True)

    def test_confirmed_transfer_uses_previewed_snapshot(self):
        def transport(action, **kwargs):
            if action == "database-report":
                return json.dumps(server.db_report(server.DB))
            self.assertEqual(action, "database-replace")
            server.replace_database(self.release, kwargs["commit"], kwargs["stream"])

        self.remote.side_effect = transport
        with patch("sys.stdin.isatty", return_value=True), patch("builtins.input", return_value="REPLACE"):
            cli.sync_database(self.local, False)
        self.assertEqual(self.value(server.DB), "local")

    def test_replaces_rows_even_if_counts_match(self):
        self.replace()
        self.assertEqual(self.value(server.DB), "local")
        backup, = (server.SHARED / "data/backups").glob("before-database-*.db")
        self.assertEqual(self.value(backup), "online")
        self.service.assert_has_calls([call("stop"), call("start")])

    def test_health_check_failure_restores_original(self):
        self.check.side_effect = [None, RuntimeError("unhealthy"), None]
        with self.assertRaisesRegex(RuntimeError, "unhealthy"):
            self.replace()
        self.assertEqual(self.value(server.DB), "online")
        self.assertEqual(self.service.call_args_list, [call("stop"), call("start")] * 2)

    def test_failed_backup_starts_original(self):
        with patch.object(server, "backup", side_effect=OSError("no space")):
            with self.assertRaises(OSError):
                self.replace()
        self.assertEqual(self.value(server.DB), "online")
        self.assertEqual(self.service.call_args_list, [call("stop"), call("start")])

    def test_truncated_upload_never_stops(self):
        with self.assertRaisesRegex(RuntimeError, "上传不完整"):
            self.replace(invalid=True)
        self.service.assert_not_called()

    def test_incompatible_schema_never_stops(self):
        with closing(sqlite3.connect(self.local)) as conn:
            conn.execute("ALTER TABLE builds ADD COLUMN extra TEXT")
        with self.assertRaisesRegex(RuntimeError, "结构"):
            self.replace()
        self.service.assert_not_called()

    def test_missing_admin_never_stops(self):
        with closing(sqlite3.connect(self.local)) as conn, conn:
            conn.execute("DELETE FROM admins")
        with self.assertRaisesRegex(RuntimeError, "管理员"):
            self.replace()
        self.service.assert_not_called()
