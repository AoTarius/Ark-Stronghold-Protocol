"""Portable build files. The caller owns the transaction and the admin identity."""
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.api.admin.management import CATALOG, apply, records, validate
from app.core.database import ROOT, connect

COVENANTS = ("required_covenants", "recommended_covenants")
UNITS = {"operators": "operators", "core_operators": "operators", "assist_operators": "operator_catalog"}
LINKS = {"required_operators": "operators", "assist_operators": "operator_catalog",
         "recommended_strategies": "strategies", "recommended_equipment": "equipment"}
LABELS = {"operators": "干员", "operator_catalog": "外援", "covenants": "盟约",
          "strategies": "策略", "equipment": "装备"}
TEXT = ("description", "notes", "source_platform", "source_url")
Mode = Literal["skip", "overwrite", "copy"]


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Pact(Strict):
    name: str
    count: int | None = Field(default=None, gt=0)


class Lineup(Strict):
    name: str
    start_round: int | None = None
    end_round: int | None = None
    recommended_level: int | None = None
    operators: list[str]
    assist_operators: list[str]
    core_operators: list[str]
    description: str = ""


class PortableBuild(Strict):
    uuid: str
    name: str
    required_covenants: list[Pact]
    recommended_covenants: list[Pact]
    required_operators: list[str]
    assist_operators: list[str]
    recommended_strategies: list[str]
    recommended_equipment: list[str]
    stages: list[Lineup]
    description: str | None
    notes: str | None
    source_platform: str | None
    source_url: str | None
    is_enabled: bool

    @field_validator("uuid")
    @classmethod
    def normalize(cls, value):
        return str(UUID(value))


class Package(Strict):
    schema_version: int
    season: str
    builds: list[object] = Field(max_length=10000)


def catalogs(db):
    return {table: dict(db.execute(f"SELECT id,name FROM {table}"))
            for table in (*CATALOG, "operator_catalog")}


def export_file(db, ids=None):
    names = catalogs(db)
    rows = records(db, "builds")
    if ids is not None and set(ids) - rows.keys():
        raise ValueError("部分玩法不存在，请刷新后重试")
    output = []
    for key in sorted(rows if ids is None else set(ids)):
        row = rows[key]
        item = {"uuid": row["uuid"], "name": row["name"]}
        counts = {t["covenant_id"]: t["count"] for t in row["covenant_targets"]}
        try:
            for field in COVENANTS:
                item[field] = [{"name": names["covenants"][i], "count": counts.pop(i, None)}
                               for i in row[field]]
            if counts:
                raise ValueError(f"「{row['name']}」存在未关联的盟约人数")
            for field, table in LINKS.items():
                item[field] = [names[table][i] for i in row[field]]
            item["stages"] = [{**stage, **{field: [names[table][i] for i in stage.get(field, [])]
                                           for field, table in UNITS.items()}} for stage in row["stages"]]
        except KeyError as exc:
            raise ValueError(f"「{row['name']}」引用的资料 ID {exc} 已不存在") from exc
        item.update({field: row[field] for field in TEXT})
        item["is_enabled"] = bool(row["is_enabled"])
        output.append(PortableBuild.model_validate(item).model_dump())
    return {"schema_version": 1, "season": "规程", "builds": output}


def resolve(db, item, lookup):
    def ids(table, names):
        result = []
        for name in names:
            if name not in lookup[table]:
                raise ValueError(f"未匹配{LABELS[table]}「{name}」")
            result.append(lookup[table][name])
        if len(set(result)) != len(result):
            raise ValueError(f"{LABELS[table]}列表存在重复项")
        return result

    values = item.model_dump(exclude={"uuid"})
    values["is_enabled"] = int(item.is_enabled)
    values["covenant_targets"] = []
    for field in COVENANTS:
        pacts = getattr(item, field)
        values[field] = ids("covenants", [p.name for p in pacts])
        for pact, key in zip(pacts, values[field]):
            if pact.count is not None:
                values["covenant_targets"].append({"covenant_id": key, "count": pact.count})
    for field, table in LINKS.items():
        values[field] = ids(table, values[field])
    for stage in values["stages"]:
        for field, table in UNITS.items():
            stage[field] = ids(table, stage[field])
    return validate(db, "builds", values)


def plan(db, document, mode: Mode):
    try:
        package = Package.model_validate(document)
    except ValidationError as exc:
        raise ValueError("请选择 v1 玩法文件，旧版 ID 数组需从原库重新导出") from exc
    if package.schema_version != 1 or package.season != "规程":
        raise ValueError("仅支持规程赛季的 v1 玩法文件")
    lookup = {t: {name: i for i, name in rows.items()} for t, rows in catalogs(db).items()}
    existing = {r["uuid"]: r for r in records(db, "builds").values()}
    actions, seen, issues, duplicates = [], set(), [], []
    for index, raw in enumerate(package.builds, 1):
        name = str(raw.get("name", ""))[:120] if isinstance(raw, dict) else ""
        try:
            item = PortableBuild.model_validate(raw)
            if item.uuid in seen:
                raise ValueError("文件内 UUID 重复")
            seen.add(item.uuid)
            before = existing.get(item.uuid)
            values = resolve(db, item, lookup)
            if before:
                duplicates.append({"index": index, "name": name, "original": before["name"]})
                if mode == "skip":
                    continue
                if mode == "copy":
                    before = None
            if not before and item.uuid not in existing:
                values["uuid"] = item.uuid
            actions.append((before, values))
        except ValidationError as exc:
            field = ".".join(map(str, exc.errors()[0]["loc"]))
            issues.append({"index": index, "name": name, "reason": f"字段缺失或格式错误：{field}"})
        except (ValueError, HTTPException) as exc:
            reason = exc.detail if isinstance(exc, HTTPException) else str(exc)
            issues.append({"index": index, "name": name, "reason": reason})
    updated = sum(before is not None for before, _ in actions)
    report = {"total": len(package.builds), "created": len(actions) - updated, "updated": updated,
              "skipped": len(duplicates) if mode == "skip" else 0, "issues": issues, "duplicates": duplicates}
    payload = json.dumps([mode, document, actions, report], sort_keys=True, ensure_ascii=False)
    report["token"] = hashlib.sha256(payload.encode()).hexdigest()
    return report, actions


def backup(db):
    # 当前连接已持有 BEGIN IMMEDIATE，独立只读快照不会与本次写操作交错。
    path = Path(db.execute("PRAGMA database_list").fetchone()["file"])
    folder = ROOT / "data/backups"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"before-import-{uuid4()}.db"
    target.touch(mode=0o600, exist_ok=False)
    with closing(connect(path)) as source, closing(sqlite3.connect(target)) as dest:
        source.backup(dest)
        if dest.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("备份未通过完整性检查")
    return target.name


def execute(db, uid, report, actions):
    if report["issues"]:
        raise ValueError("存在未通过校验的玩法，请先修正文件")
    if report["updated"]:
        report["backup"] = backup(db)
    for before, values in actions:
        apply(db, uid, "builds", before, values, source="import")
    return report
