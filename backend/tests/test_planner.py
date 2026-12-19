import sqlite3
import unittest

from fastapi import HTTPException
from app.api.public.operators import directory
from app.api.public.planner import Selection, analyze, build_detail
from migrate_db import apply_migrations
from app.api.admin.management import BuildStatus, Edit, save, validate, apply, records, set_build_status


class PlannerTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        apply_migrations(self.db, initialize=True)
        self.db.executescript("""
            INSERT INTO covenants(name,type,activation_count,description,icon_path) VALUES
              ('甲','core',3,'',''),('乙','core',3,'',''),
              ('灵巧','secondary',2,'',''),('奇迹','secondary',2,'','');
            INSERT INTO operators(name,profession,tier,icon_path,trait_type,trait_icon_path,trait_description)
              VALUES ('云迹','特种',2,'','','',''),('双核心','先锋',1,'','','',''),('单核心','先锋',1,'','','','');
            INSERT INTO operator_covenants VALUES (1,3),(1,4),(2,1),(2,2),(3,1),(3,3);
            INSERT INTO strategies(name,category,initial_hp,command_name,command_type,description,icon_path)
              VALUES ('森蚺','general',29,'暴躁铁皮','被动效果','','');
            INSERT INTO builds(name,required_operators,recommended_strategies,required_covenants,is_enabled)
              VALUES ('云迹流','[1]','[1]','[]',1),('甲流','[]','[]','[1]',1),('已停用','[]','[]','[]',0);
        """)

    def query(self, bans=(), **prefs):
        return analyze(self.db, Selection(banned_covenants=bans, **prefs))

    def test_recommended_operator_tier(self):
        build = next(b for b in self.query()["builds"] if b["id"] == 1)
        self.assertEqual(build["required_operators"][0]["tier"], 2)
        self.assertNotIn("tier", build["recommended_strategies"][0])

    def test_recommendation_targets(self):
        save("builds", Edit(id=1, values={
            "required_covenants": [1], "recommended_covenants": [3, 4],
            "covenant_targets": [{"covenant_id": 1, "count": 3}, {"covenant_id": 3, "count": 2}]
        }), None, self.db)
        item = self.query()["builds"][0]
        self.assertEqual(item["required_covenants"][0]["count"], 3)
        self.assertEqual([c["count"] for c in item["recommended_covenants"]], [2, None])
        self.assertNotIn("covenant_targets", item)

    def test_bans(self):
        self.assertEqual(self.query([3])["banned_count"], 0)
        self.assertEqual(self.query([1])["banned_count"], 1)
        self.assertEqual(self.query([1, 2])["banned_count"], 2)
        result = self.query([3, 4])
        self.assertEqual(result["banned_count"], 1)
        self.assertEqual([g["operators"][0]["name"] for g in result["groups"]], ["云迹", "云迹"])
        self.assertEqual(self.query([1, 3, 4])["builds"], [])

    def test_display_all_banned_memberships_in_descending_tier(self):
        self.db.executescript("""
            INSERT INTO operators(name,profession,tier,icon_path,trait_type,trait_icon_path,trait_description)
              VALUES ('高阶干员','狙击',6,'','','','');
            INSERT INTO operator_covenants VALUES (4,1),(4,3);
        """)
        self.assertEqual(self.query([3])["banned_count"], 0)
        result = self.query([1, 3, 4])
        groups = {g["covenant"]["name"]: [o["name"] for o in g["operators"]]
                  for g in result["groups"]}
        self.assertEqual(groups["甲"], ["高阶干员", "单核心"])
        self.assertEqual(groups["灵巧"], ["高阶干员", "云迹", "单核心"])
        self.assertEqual(groups["奇迹"], ["云迹"])
        self.assertEqual(result["banned_count"], 3)

    def test_optional_covenants(self):
        original = records(self.db, "builds")[1]
        self.assertEqual(original["recommended_covenants"], [])
        values = validate(self.db, "builds", {"recommended_covenants": [1, 3, 1]}, original)
        apply(self.db, None, "builds", original, values)
        self.assertEqual(records(self.db, "builds")[1]["recommended_covenants"], [1, 3])
        for bans, flags in [([], [False, False]), ([1], [True, False]), ([1, 3], [True, True])]:
            build = self.query(bans)["builds"][0]
            self.assertEqual(build["id"], 1)
            self.assertEqual([c["is_banned"] for c in build["recommended_covenants"]], flags)
            self.assertEqual(build["score"], 0)
        self.assertEqual(self.query([1, 3, 4])["builds"], [])
        with self.assertRaises(HTTPException):
            validate(self.db, "builds", {"required_covenants": [1], "recommended_covenants": [1]}, original)

    def test_recommended_equipment(self):
        self.db.executescript("""
            INSERT INTO equipment(name,tier,price,base_effect,icon_path,is_enabled)
            VALUES ('甲装备',1,1,'攻击','',1),('乙装备',2,2,'防御','',1),('停用',3,3,'回复','',0);
        """)
        before = self.query()
        original = records(self.db, "builds")[1]
        self.assertEqual(original["recommended_equipment"], [])
        self.assertNotIn("recommended_equipment", before["builds"][0])
        for invalid in ([3], [999], [True], ["1"]):
            with self.assertRaises(HTTPException):
                validate(self.db, "builds", {"recommended_equipment": invalid}, original)
        for ids, expected in [([2, 1, 2], [2, 1]), ([], [])]:
            original = records(self.db, "builds")[1]
            values = validate(self.db, "builds", {"recommended_equipment": ids}, original)
            apply(self.db, None, "builds", original, values)
            self.assertEqual(records(self.db, "builds")[1]["recommended_equipment"], expected)
            self.assertEqual([(b["id"], b["score"]) for b in self.query()["builds"]],
                             [(b["id"], b["score"]) for b in before["builds"]])

    def test_build_guide_round_trip(self):
        def update(**values):
            save("builds", Edit(id=1, values=values), None, self.db)
            return records(self.db, "builds")[1]

        original = records(self.db, "builds")[1]
        self.assertEqual(original["stages"], [])
        self.assertEqual(original["covenant_targets"], [])
        targets = [{"covenant_id": 1, "count": 6}]
        stage = dict(name="前期", start_round=1, end_round=6, recommended_level=2,
                     operators=[3, 1], core_operators=[3], assist_operators=[], description="过渡")
        row = update(recommended_covenants=[1], covenant_targets=targets, stages=[stage, {"name": "后期"}])
        self.assertEqual(row["stages"][0], stage)
        self.assertEqual(row["covenant_targets"], targets)
        self.assertEqual(update(notes="备注")["stages"], row["stages"])
        self.assertEqual(update(stages=row["stages"][::-1])["stages"][1], stage)
        # 甲被禁后，阶段干员 3 被移除，玩法 1 仍然可用。
        builds = self.query([1])["builds"]
        self.assertEqual([b["id"] for b in builds], [1])
        self.assertEqual(builds[0]["score"], 0)
        cleared = update(stages=[], covenant_targets=[])
        self.assertEqual(cleared["stages"], [])
        self.assertEqual(cleared["covenant_targets"], [])

    def test_invalid_build_guide(self):
        original = records(self.db, "builds")[1]
        target = {"covenant_id": 1, "count": 3}
        with self.assertRaises(HTTPException):
            validate(self.db, "builds", {"covenant_targets": [target]}, original)
        original["required_covenants"] = [1]
        self.assertEqual(validate(self.db, "builds", {"covenant_targets": [target]}, original)["covenant_targets"], [target])
        for targets in [[target, target], [dict(target, count=0)], [dict(target, count=True)],
                        [dict(target, covenant_id=999)], "[]"]:
            with self.assertRaises(HTTPException):
                validate(self.db, "builds", {"covenant_targets": targets}, original)
        for fields in [dict(name=" "), dict(start_round=6, end_round=4), dict(end_round=16),
                       dict(recommended_level=7), dict(operators=[999]), dict(core_operators=[2])]:
            with self.assertRaises(HTTPException):
                validate(self.db, "builds", {"stages": [dict({"name": "前期"}, **fields)]}, original)

    def test_assist_eligibility_and_display(self):
        self.db.executescript("""
            INSERT INTO operator_catalog(char_id,name,icon_path,profession,subprofession)
            VALUES ('a','单核心','a.png','先锋',''), ('b','外援','b.png','术师','');
            UPDATE operators SET catalog_id=1 WHERE id=3;
        """)
        def update(ids, stage_ids):
            save("builds", Edit(id=1, values={"assist_operators": ids,
                 "stages": [{"name": "开局", "assist_operators": stage_ids}]}), None, self.db)

        for invalid in ([1], [999], [True], ["2"]):
            with self.assertRaises(HTTPException):
                update(invalid, [])
            with self.assertRaises(HTTPException):
                update([], invalid)
        update([2, 2], [2, 2])
        row = records(self.db, "builds")[1]
        self.assertEqual(row["assist_operators"], [2])
        self.assertEqual(row["stages"][0]["assist_operators"], [2])
        self.db.execute("UPDATE operators SET is_enabled=0 WHERE id=3")
        update([1, 2], [1])
        build = self.query([1])["builds"][0]
        self.assertEqual([a["id"] for a in build["assist_operators"]], [1, 2])
        self.assertEqual(build["score"], 0)
        self.db.execute("UPDATE operators SET is_enabled=1 WHERE id=3")
        self.assertEqual([a["id"] for a in self.query([1])["builds"][0]["assist_operators"]], [2])
        self.assertEqual(records(self.db, "builds")[1]["assist_operators"], [1, 2])
        update([], [])

    def test_catalog_directory(self):
        self.db.executescript("""
            INSERT INTO equipment(name,tier,price,icon_path,base_effect,advanced_effect,is_enabled)
            VALUES ('甲',1,1,'','攻击','强化',1),('乙',6,8,'','防御',NULL,1),('丙',3,3,'','生命',NULL,0);
            UPDATE strategies SET command_cost=0,unlock_condition='通关';
            UPDATE operators SET is_enabled=0 WHERE id=2;
        """)
        result = directory(self.db)
        self.assertEqual([e["name"] for e in result["equipment"]], ["乙", "甲"])
        self.assertEqual(result["equipment"][1]["advanced_effect"], "强化")
        self.assertEqual(result["strategies"][0]["command_cost"], 0)
        self.assertEqual(result["strategies"][0]["unlock_condition"], "通关")
        self.assertEqual([o["id"] for o in result["operators"] if 1 in o["covenant_ids"]], [3])
        self.db.execute("UPDATE strategies SET is_enabled=0")
        self.assertFalse(directory(self.db)["strategies"])

    def test_operator_directory(self):
        self.db.executescript("""
            INSERT INTO operator_catalog(char_id,name,icon_path,profession,subprofession)
            VALUES ('a','外援','a.png','近卫','');
            UPDATE builds SET stages='[{"operators":[1,2]}]' WHERE id=1;
            UPDATE builds SET assist_operators='[1]' WHERE id=2;
            UPDATE builds SET required_operators='[1]' WHERE id=3;
        """)
        result = directory(self.db)
        roster = {o["id"]: o for o in result["operators"]}
        self.assertEqual(roster[1]["build_ids"], [1])
        self.assertEqual(roster[2]["build_ids"], [1])
        self.assertEqual(roster[1]["covenant_ids"], [3, 4])
        self.assertEqual(result["assists"][0]["build_ids"], [2])
        self.assertEqual([b["id"] for b in result["builds"]], [1, 2])
        self.db.execute("UPDATE operators SET catalog_id=1 WHERE id=3")
        self.assertFalse(directory(self.db)["assists"])
        self.db.execute("UPDATE operators SET is_enabled=0 WHERE id=3")
        self.assertEqual(directory(self.db)["assists"][0]["build_ids"], [2])

    def test_build_detail(self):
        for unavailable in (3, 999):
            with self.assertRaises(HTTPException) as error:
                build_detail(self.db, unavailable)
            self.assertEqual(error.exception.status_code, 404)
        self.db.executescript("""
            INSERT INTO operator_catalog(char_id,name,icon_path,profession,subprofession)
            VALUES ('a','外援','a.png','近卫','');
            INSERT INTO equipment(name,tier,price,base_effect,icon_path)
            VALUES ('装备',1,1,'攻击','a.png');
        """)
        save("builds", Edit(id=1, values={
            "recommended_covenants": [3], "covenant_targets": [{"covenant_id": 3, "count": 2}],
            "recommended_equipment": [1], "assist_operators": [1],
            "stages": [{"name": "开局", "operators": [2, 1], "core_operators": [1]},
                       {"name": "终盘", "assist_operators": [1], "description": "补齐输出"}]
        }), None, self.db)
        guide = build_detail(self.db, 1)
        self.assertIsNone(guide["description"])
        self.assertEqual(guide["recommended_equipment"][0]["base_effect"], "攻击")
        self.assertEqual(guide["recommended_covenants"][0]["count"], 2)
        first, last = guide["stages"]
        self.assertEqual([(o["id"], o["is_core"]) for o in first["operators"]], [(2, False), (1, True)])
        self.assertEqual(last["assist_operators"][0]["name"], "外援")
        self.assertNotIn("stages", self.query()["builds"][0])
        self.db.execute("UPDATE operators SET catalog_id=1 WHERE id=2")
        self.assertEqual(build_detail(self.db, 1)["stages"][1]["assist_operators"], [])

    def test_batch_status(self):
        def change(ids, enabled):
            return set_build_status(BuildStatus(ids=ids, enabled=enabled), None, self.db)["changed"]

        with self.assertRaises(HTTPException):
            change([1, 999], False)
        self.assertEqual(change([1, 1, 2, 3], False), 2)
        self.assertEqual(self.query()["builds"], [])
        self.db.execute("UPDATE operators SET is_enabled=0 WHERE id=1")
        with self.assertRaises(HTTPException):
            change([2, 1], True)
        self.assertEqual(self.query()["builds"], [])
        self.assertEqual(change([2], True), 1)
        self.assertEqual([b["id"] for b in self.query()["builds"]], [2])
        self.assertEqual(self.db.execute("SELECT count(*) FROM change_logs").fetchone()[0], 3)

    def test_preferences(self):
        for prefs, order in [
            ({}, [1, 2]), ({"preferred_covenants": [1]}, [2, 1]),
            ({"disliked_strategies": [1]}, [2, 1]), ({"preferred_strategies": [1]}, [1, 2])
        ]:
            self.assertEqual([b["id"] for b in self.query(**prefs)["builds"]], order)
        with self.assertRaises(HTTPException):
            self.query([1], preferred_covenants=[1])
        self.db.execute("UPDATE covenants SET is_bannable=0 WHERE id=3")
        with self.assertRaises(HTTPException):
            self.query([3])
        self.assertEqual(self.query([4])["banned_count"], 0)
