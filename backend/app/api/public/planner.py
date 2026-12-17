import json
from contextlib import closing

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, StrictInt

from app.core.database import connect

router = APIRouter(prefix="/api/planner")


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    banned_covenants: set[StrictInt] = set()
    preferred_covenants: set[StrictInt] = set()
    disliked_covenants: set[StrictInt] = set()
    preferred_strategies: set[StrictInt] = set()
    disliked_strategies: set[StrictInt] = set()


def catalog(db):
    return {
        "covenants": [dict(r) for r in db.execute(
            "SELECT id,name,icon_path,type,is_bannable FROM covenants WHERE is_enabled ORDER BY sort_order,id")],
        "strategies": [dict(r) for r in db.execute(
            "SELECT id,name,icon_path,command_name FROM strategies WHERE is_enabled ORDER BY id")],
    }


@router.get("/options")
def options():
    with closing(connect()) as db:
        db.execute("BEGIN")
        return catalog(db)


def analyze(db, s):
    data = catalog(db)
    cov = {x["id"]: x for x in data["covenants"]}
    strategies = {x["id"]: x for x in data["strategies"]}
    core = {i for i, c in cov.items() if c["type"] == "core"}
    bans = s.banned_covenants
    if not bans <= {i for i, c in cov.items() if c["is_bannable"]}:
        raise HTTPException(422, "包含不可禁用的盟约")
    for likes, dislikes, allowed in [
        (s.preferred_covenants, s.disliked_covenants, core - bans),
        (s.preferred_strategies, s.disliked_strategies, strategies.keys()),
    ]:
        if likes & dislikes or not (likes | dislikes) <= allowed:
            raise HTTPException(422, "偏好冲突或选项已更新，请刷新页面")

    operators = {r["id"]: dict(r) for r in db.execute(
        "SELECT id,name,icon_path,tier FROM operators WHERE is_enabled ORDER BY tier DESC,id")}
    memberships = {i: set() for i in operators}
    for op, c in db.execute("SELECT operator_id,covenant_id FROM operator_covenants"):
        if op in operators and c in cov:
            memberships[op].add(c)

    groups = {i: [] for i in cov if i in bans}
    removed = set()
    for op, ids in memberships.items():
        relevant = ids & core or ids
        if relevant and relevant <= bans:
            removed.add(op)
            # 禁用判定优先看核心盟约，展示则覆盖该干员所属的所有已禁盟约。
            for i in ids & bans:
                groups[i].append(operators[op])

    # 仅展示当前符合资格的外援，不参与禁用判定和评分。
    assists = {r["id"]: dict(r) for r in db.execute("SELECT id,name,icon_path FROM available_assists")}
    results = []
    # 玩家端只返回已展示的字段，管理端的推荐装备 ID 留在后台。
    for row in db.execute("""
        SELECT id, name, required_covenants, required_operators, recommended_strategies,
               description, notes, source_platform, source_url, is_enabled, created_at,
               updated_at, recommended_covenants, assist_operators, covenant_targets FROM builds WHERE is_enabled
    """):
        cs, ops, st = [json.loads(row[k]) for k in
                       ("required_covenants", "required_operators", "recommended_strategies")]
        if not set(cs) <= cov.keys() - bans or not set(ops) <= operators.keys() - removed:
            continue
        score = (len(set(cs) & s.preferred_covenants) - len(set(cs) & s.disliked_covenants)
                 + len(set(st) & s.preferred_strategies) - len(set(st) & s.disliked_strategies))
        # 辅助盟约只提供体验提示，不参与淘汰或偏好计分。
        fields = dict(row)
        targets = {t["covenant_id"]: t["count"] for t in json.loads(fields.pop("covenant_targets"))}
        recommended = [
            {**cov[i], "is_banned": i in bans, "count": targets.get(i)}
            for i in json.loads(row["recommended_covenants"]) if i in cov
        ]
        results.append({**fields, "score": score,
                        "required_covenants": [dict(cov[i], count=targets.get(i)) for i in cs],
                        "assist_operators": [assists[i] for i in json.loads(row["assist_operators"]) if i in assists],
                        "recommended_covenants": recommended,
                        "required_operators": [operators[i] for i in ops],
                        "recommended_strategies": [strategies[i] for i in st if i in strategies]})
    return {"groups": [{"covenant": cov[i], "operators": ops} for i, ops in groups.items()],
            "banned_count": len(removed), "builds": sorted(results, key=lambda b: (-b["score"], b["id"]))}


@router.post("/recommend")
def recommend(selection: Selection):
    with closing(connect()) as db:
        db.execute("BEGIN")
        return analyze(db, selection)


def build_detail(db, build_id: int):
    row = db.execute("""
        SELECT name, description, notes, source_platform, source_url, required_covenants,
               recommended_covenants, required_operators, recommended_strategies,
               recommended_equipment, assist_operators, covenant_targets, stages
        FROM builds WHERE id=? AND is_enabled
    """, (build_id,)).fetchone()
    if not row:
        raise HTTPException(404, "玩法不存在或已下架")
    detail = dict(row)
    targets = {t["covenant_id"]: t["count"] for t in json.loads(detail.pop("covenant_targets"))}
    stages = json.loads(detail["stages"])

    # 一类资料只查一次，按玩法及各阶段保存的顺序返回。
    def resolve(table, fields, extra="", condition="is_enabled"):
        groups = [(detail, key) for key in fields]
        if table in ("operators", "available_assists"):
            key = "operators" if table == "operators" else "assist_operators"
            groups.extend((stage, key) for stage in stages)
        for obj, key in groups:
            if obj is detail:
                obj[key] = json.loads(obj[key])
        ids = {i for obj, key in groups for i in obj.get(key, [])}
        if not ids:
            for obj, key in groups:
                obj[key] = []
            return
        params = ",".join("?" for _ in ids)
        items = {r["id"]: dict(r) for r in db.execute(
            f"SELECT id,name,icon_path{extra} FROM {table} WHERE {condition} AND id IN ({params})", tuple(ids))}
        for obj, key in groups:
            obj[key] = [items[i] for i in obj.get(key, []) if i in items]

    resolve("covenants", ["required_covenants", "recommended_covenants"])
    resolve("strategies", ["recommended_strategies"], ",command_name")
    resolve("equipment", ["recommended_equipment"], ",base_effect,advanced_effect")
    resolve("operators", ["required_operators"], ",tier")
    resolve("available_assists", ["assist_operators"], condition="1")
    for key in ("required_covenants", "recommended_covenants"):
        for item in detail[key]:
            item["count"] = targets.get(item["id"])
    for stage in stages:
        cores = set(stage.pop("core_operators"))
        stage["operators"] = [dict(op, is_core=op["id"] in cores) for op in stage["operators"]]
    detail["stages"] = stages
    return detail


@router.get("/builds/{build_id}")
def detail(build_id: int):
    if not 0 < build_id < 2**63:
        raise HTTPException(404, "玩法不存在或已下架")
    with closing(connect()) as db:
        db.execute("BEGIN")
        return build_detail(db, build_id)
