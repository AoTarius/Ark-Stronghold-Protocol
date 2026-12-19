import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.services.system_info import system_info


class SystemInfoTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA user_version=9")

    def test_preview_and_live_release(self):
        release = self.root / "releases/v1.0.1"
        release.mkdir(parents=True)
        (release / "VERSION").write_text("v1.0.1\n")
        (release / "REVISION").write_text("a" * 40 + "\n")
        self.assertEqual(system_info(self.db, release)["environment"], "preview")
        (self.root / "current").symlink_to("releases/v1.0.1")
        self.assertEqual(system_info(self.db, release), {
            "version": "v1.0.1", "revision": "a" * 40,
            "database_version": 9, "environment": "production",
        })

    def test_development(self):
        (self.root / ".git").mkdir()
        with patch("subprocess.check_output", return_value="b" * 40 + "\n"):
            info = system_info(self.db, self.root)
        self.assertEqual(info["environment"], "development")
        self.assertIsNone(info["version"])
        self.assertEqual(info["revision"], "b" * 40)

    def test_missing_or_invalid_metadata(self):
        (self.root / "VERSION").write_text("bad version")
        info = system_info(self.db, self.root)
        self.assertIsNone(info["revision"])
        self.assertIsNone(info["version"])
        self.assertEqual(info["environment"], "unknown")
