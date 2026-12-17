import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.core.database import connect
from migrate_db import apply_migrations
from sync_operators import additions, sync


class SyncOperatorsTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for module in ("sync_operators", "app.services.build_transfer"):
            patcher = patch(module + ".ROOT", self.root)
            patcher.start()
            self.addCleanup(patcher.stop)
        (self.root / "assets").mkdir()
        (self.root / "assets/icon.png").touch()
        path = self.root / "db"
        path.touch()
        self.db = connect(path)
        self.addCleanup(self.db.close)
        with self.db:
            apply_migrations(self.db, initialize=True)
            self.db.execute("""INSERT INTO operators(name,profession,tier,icon_path,trait_type,trait_icon_path,trait_description)
                               VALUES ('局内','先锋',1,'','','','')""")
        self.row = dict(name="局内", char_id="a", icon_path="icon.png", profession="先锋",
                        subprofession="", nation="", faction="")

    def test_preview_apply_and_repeat(self):
        rows = [self.row, dict(self.row, char_id="b", name="外援")]
        with self.db:
            sync(self.db, rows)
        self.assertEqual(self.db.execute("SELECT count(*) FROM operator_catalog").fetchone()[0], 0)
        with self.db:
            sync(self.db, rows, True)
        self.assertEqual(self.db.execute("SELECT catalog_id FROM operators").fetchone()[0], 1)
        self.assertEqual([r[0] for r in self.db.execute("SELECT name FROM available_assists")], ["外援"])
        with self.db:
            sync(self.db, rows, True)
        self.assertEqual(self.db.execute("SELECT count(*) FROM operator_catalog").fetchone()[0], 2)
        backups = list((self.root / "data/backups").glob("*.db"))
        self.assertEqual(len(backups), 1)
        backup = connect(backups[0])
        self.addCleanup(backup.close)
        self.assertEqual(backup.execute("SELECT count(*) FROM operator_catalog").fetchone()[0], 0)
        with self.assertRaises(ValueError):
            additions(self.db, [dict(self.row, name="改名")])

    def test_conflict_and_missing_icon(self):
        for row in (dict(self.row, char_id="b"), dict(self.row, name="其它"),
                    dict(self.row, char_id="b", name="其它", icon_path="missing.png")):
            with self.assertRaises(ValueError):
                additions(self.db, [self.row, row])
