"""Exercise the real rsync client with temporary local folders, without SSH."""
import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from cli import sync_assets


@unittest.skipUnless(shutil.which("rsync"), "requires rsync")
class AssetSyncTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / "assets"
        self.target = Path(tmp.name) / "shared"
        for root in (self.source, self.target):
            (root / "operators").mkdir(parents=True)

    def sync(self, preview=False):
        with redirect_stdout(io.StringIO()) as output:
            sync_assets(self.source, str(self.target) + "/", preview)
        return output.getvalue()

    def test_preview_upload_and_repeat(self):
        src = self.source / "operators"
        dst = self.target / "operators"
        (src / "新 干员.png").write_bytes(b"new")
        (src / "old.png").write_bytes(b"local")
        (dst / "old.png").write_bytes(b"server")
        (dst / "extra.png").write_bytes(b"extra")
        (src / "._hidden.png").write_bytes(b"meta")
        (src / "other.db").write_bytes(b"private")
        (src / "link.png").symlink_to(src / "other.db")
        (self.source / "traits").symlink_to(src)
        self.assertIn("待补传 1 张", self.sync(True))
        self.assertFalse((dst / "新 干员.png").exists())
        self.assertIn("已补传 1 张", self.sync())
        self.assertEqual((dst / "新 干员.png").read_bytes(), b"new")
        self.assertEqual((dst / "old.png").read_bytes(), b"server")
        self.assertEqual((dst / "extra.png").read_bytes(), b"extra")
        self.assertEqual(len(list(self.target.rglob("*"))), 4)
        self.assertIn("已补传 0 张", self.sync())

    def test_empty_file_stops_before_transfer(self):
        (self.source / "operators/empty.png").touch()
        with self.assertRaisesRegex(SystemExit, "图片为空"):
            self.sync()
