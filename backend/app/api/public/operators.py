"""玩家图鉴中的已启用条目和当前可选外援。两类单位的 ID 分属不同表。"""
import json
from contextlib import closing

from fastapi import APIRouter

from app.core.database import connect

router = APIRouter(prefix="/api/operators")


def directory(db):
    covenants = {r["id"]: dict(r) for r in db.execute("""
        SELECT id,name,type,icon_path,source_url,activation_count,description,extra_description
        FROM covenants WHERE is_enabled ORDER BY sort_order,id
    """)}
    operators = {r["id"]: dict(r, covenant_ids=[], build_ids=[]) for r in db.execute("""
        SELECT o.id,o.name,o.icon_path,o.profession,o.tier,o.trait_type,o.trait_icon_path,
               o.trait_description,o.trait_enhanced,o.source_url,c.subprofession,c.nation,c.faction
        FROM operators o LEFT JOIN operator_catalog c ON c.id=o.catalog_id
        WHERE o.is_enabled ORDER BY o.tier DESC,o.id
    """)}
    for op, covenant in db.execute("""
        SELECT oc.operator_id,c.id FROM operator_covenants oc JOIN covenants c ON c.id=oc.covenant_id
        WHERE c.is_enabled ORDER BY c.sort_order,c.id
    """):
        if op in operators:
            operators[op]["covenant_ids"].append(covenant)

    assists = {r["id"]: dict(r, build_ids=[]) for r in db.execute("""
        SELECT id,name,icon_path,profession,subprofession,nation,faction FROM available_assists ORDER BY id
    """)}
    builds = []
    for row in db.execute("""
        SELECT id,name,required_operators,assist_operators,stages FROM builds WHERE is_enabled ORDER BY id
    """):
        builds.append({"id": row["id"], "name": row["name"]})
        stages = json.loads(row["stages"])
        for group, field, stage_field in ((operators, "required_operators", "operators"),
                                          (assists, "assist_operators", "assist_operators")):
            ids = set(json.loads(row[field]))
            for stage in stages:
                ids.update(stage.get(stage_field, []))
            for item_id in ids & group.keys():
                group[item_id]["build_ids"].append(row["id"])
    equipment = [dict(r) for r in db.execute("""
        SELECT id,name,icon_path,source_url,tier,price,base_effect,advanced_effect,description,notes
        FROM equipment WHERE is_enabled ORDER BY tier DESC,id
    """)]
    strategies = [dict(r) for r in db.execute("""
        SELECT id,name,icon_path,source_url,category,initial_hp,command_name,command_type,
               command_cost,description,unlock_condition,notes
        FROM strategies WHERE is_enabled ORDER BY id
    """)]
    return {"equipment": equipment, "strategies": strategies,
            "operators": list(operators.values()), "assists": list(assists.values()),
            "covenants": list(covenants.values()), "builds": builds}


@router.get("")
def get_directory():
    with closing(connect()) as db:
        db.execute("BEGIN")
        return directory(db)
