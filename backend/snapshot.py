import json
import sqlite3

from app.core.database import ROOT

SNAPSHOT = ROOT / "data/processed/prts.json"
MANAGED = {"id", "catalog_id", "created_at", "updated_at", "is_enabled", "is_bannable"}


def insert_catalog(db: sqlite3.Connection, table: str, data: dict) -> None:
    columns = [
        row["name"] for row in db.execute(f"PRAGMA table_info({table})")
        if row["name"] not in MANAGED
    ]
    if not data[table] or any(set(row) != set(columns) for row in data[table]):
        raise ValueError(f"{table} 快照为空或字段与结构不一致")
    params = ", ".join(f":{field}" for field in columns)
    db.executemany(
        f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({params})",
        data[table],
    )


def import_operators(db: sqlite3.Connection) -> None:
    """首次建库或 v6 升级时导入全量名单，同名局内单位自动关联。"""
    rows = json.loads((SNAPSHOT.parent / "assist_operators.json").read_text(encoding="utf-8"))["operators"]
    if not rows:
        raise ValueError("全量干员快照为空，请先运行 assist.py --fetch")
    insert_operators(db, rows)


def insert_operators(db: sqlite3.Connection, rows: list[dict]) -> None:
    db.executemany("""
        INSERT INTO operator_catalog(char_id,name,icon_path,profession,subprofession,nation,faction)
        VALUES (:char_id,:name,:icon_path,:profession,:subprofession,:nation,:faction)
    """, rows)
    db.executemany("""
        UPDATE operators SET catalog_id = (SELECT id FROM operator_catalog WHERE char_id=:char_id)
        WHERE name=:name AND catalog_id IS NULL
    """, rows)


def restore_assists(db: sqlite3.Connection) -> None:
    """仅处理导入器生成的整行缺失标记，保留人工修改及未匹配的名字。"""
    lookup = dict(db.execute("SELECT name,id FROM available_assists"))
    prefix = "本地干员库未收录："
    for build_id, raw in db.execute("SELECT id,stages FROM builds WHERE stages LIKE '%本地干员库未收录：%'").fetchall():
        stages = json.loads(raw)
        assists = []
        for stage in stages:
            lines = []
            ids = []
            for line in stage["description"].split("\n"):
                if line.startswith(prefix):
                    names = line.removeprefix(prefix).split("、")
                    ids.extend(lookup[n] for n in names if n in lookup)
                    unresolved = [n for n in names if n not in lookup]
                    if not unresolved:
                        continue
                    line = prefix + "、".join(unresolved)
                lines.append(line)
            if ids:
                stage["assist_operators"] = list(dict.fromkeys(ids))
                stage["description"] = "\n".join(lines)
                assists.extend(ids)
        if assists:
            db.execute("""UPDATE builds SET assist_operators=?, stages=?,
                       updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?""",
                       (json.dumps(list(dict.fromkeys(assists))), json.dumps(stages, ensure_ascii=False), build_id))
