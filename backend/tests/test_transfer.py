import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import UUID

from fastapi import HTTPException

from app.api.admin.management import Edit, save
from app.api.admin.transfer import Import, upload
from app.core.database import connect
from app.services.build_transfer import execute, export_file, plan
from migrate_db import apply_migrations


class TransferTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db = self.create("source", 1)
        self.db.executescript("""
            INSERT INTO builds(name,required_operators,assist_operators,required_covenants,
                covenant_targets,stages,source_url)
            VALUES ('测试','[1]','[1]','[1]','[{"covenant_id":1,"count":3}]',
                '[{"name":"第一阶段","start_round":1,"operators":[1],"core_operators":[1],"assist_operators":[1]}]',
                'https://example.org');
            INSERT INTO builds(name,is_enabled) VALUES ('已停用',0);
        """)
        self.doc = export_file(self.db)

    def create(self, name, offset):
        path = self.root / name
        path.touch()
        db = connect(path)
        self.addCleanup(db.close)
        with db:
            apply_migrations(db, initialize=True)
            db.execute("INSERT INTO operators(id,name,profession,tier,icon_path,trait_type,trait_icon_path,trait_description) "
                       "VALUES (?,'局内','特种',2,'','','','')", (offset,))
            db.execute("INSERT INTO operator_catalog(id,char_id,name,icon_path,profession,subprofession) "
                       "VALUES (?,'a','外援','','近卫','')", (offset * 2 - 1,))
            db.execute("INSERT INTO covenants(id,name,type,activation_count,description,icon_path) "
                       "VALUES (?,'炎','core',3,'','')", (offset,))
        return db

    def test_round_trip_and_selection(self):
        self.assertEqual(len(export_file(self.db, [2])["builds"]), 1)
        target = self.create("target", 5)
        with target:
            execute(target, None, *plan(target, self.doc, "skip"))
        self.assertEqual(target.execute("SELECT required_operators,assist_operators FROM builds WHERE is_enabled").fetchone()[:],
                         ("[5]", "[9]"))
        self.assertEqual(export_file(target), self.doc)
        self.assertEqual(plan(target, self.doc, "skip")[0]["skipped"], 2)
        self.assertEqual(target.execute("SELECT count(*) FROM change_logs WHERE source='import'").fetchone()[0], 2)

    def test_copy_and_edit_identity(self):
        with self.db:
            execute(self.db, None, *plan(self.db, self.doc, "copy"))
            save("builds", Edit(id=1, values={"name": "已改名"}), None, self.db)
        rows = export_file(self.db)["builds"]
        self.assertEqual(len({UUID(row["uuid"]) for row in rows}), 4)
        self.assertEqual(rows[0]["uuid"], self.doc["builds"][0]["uuid"])
        with self.assertRaises(HTTPException):
            save("builds", Edit(id=1, values={"uuid": rows[1]["uuid"]}), None, self.db)

    def test_overwrite_preview_and_backup(self):
        self.doc["builds"][0]["name"] = "替换后"
        body = Import(document=self.doc, mode="overwrite")
        body.token = upload(body, self.db, None)["token"]
        with self.db:
            self.db.execute("UPDATE builds SET name='并发修改' WHERE id=1")
        with self.assertRaises(HTTPException) as stale:
            upload(body, self.db, None)
        self.assertEqual(stale.exception.status_code, 409)
        body.token = None
        body.token = upload(body, self.db, None)["token"]
        with patch("app.services.build_transfer.ROOT", self.root), self.db:
            self.db.execute("BEGIN IMMEDIATE")
            report = upload(body, self.db, None)
        backup = connect(self.root / "data/backups" / report["backup"])
        self.addCleanup(backup.close)
        self.assertEqual(export_file(backup)["builds"][0]["name"], "并发修改")
        self.assertEqual(export_file(self.db), self.doc)

    def test_invalid_batch_cannot_write(self):
        self.doc["builds"][1]["recommended_equipment"] = ["不存在"]
        report, actions = plan(self.db, self.doc, "copy")
        self.assertIn("未匹配装备", report["issues"][0]["reason"])
        with self.assertRaises(ValueError):
            execute(self.db, None, report, actions)
        self.assertEqual(len(export_file(self.db)["builds"]), 2)

    def test_version_duplicate_and_stale_assist(self):
        with self.assertRaises(ValueError):
            plan(self.db, dict(self.doc, schema_version=2), "skip")
        self.doc["builds"].append(self.doc["builds"][0])
        with self.db:
            self.db.execute("UPDATE operators SET catalog_id=1")
        report, _ = plan(self.db, self.doc, "overwrite")
        self.assertEqual([i["index"] for i in report["issues"]], [1, 3])

    def test_write_failure_rolls_back(self):
        self.db.execute("CREATE TRIGGER fail BEFORE INSERT ON builds WHEN NEW.name='已停用' "
                        "BEGIN SELECT RAISE(ABORT,'failed'); END")
        with self.assertRaises(sqlite3.IntegrityError), self.db:
            execute(self.db, None, *plan(self.db, self.doc, "copy"))
        self.assertEqual(export_file(self.db), self.doc)
        self.assertEqual(self.db.execute("SELECT count(*) FROM change_logs").fetchone()[0], 0)
