"""从本地快照首次建库，不覆盖已有数据库。"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from app.core.database import DATABASE, connect
from migrate_db import apply_migrations
from snapshot import MANAGED, SNAPSHOT, import_operators, insert_catalog

TABLES = ("operators", "covenants", "strategies", "equipment")


def seed(db: sqlite3.Connection, data: dict) -> None:
    ids = {}
    for table in TABLES:
        insert_catalog(db, table, data)
        ids[table] = dict(db.execute(f"SELECT name, id FROM {table}"))

    import_operators(db)
    db.executemany(
        "INSERT INTO operator_covenants (operator_id, covenant_id) VALUES (?, ?)",
        ((ids["operators"][pair["operator_name"]], ids["covenants"][pair["covenant_name"]])
         for pair in data["operator_covenants"]),
    )


def verify(db: sqlite3.Connection, data: dict) -> None:
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("SQLite 完整性检查失败")
    if db.execute("PRAGMA foreign_key_check").fetchall():
        raise ValueError("存在无效外键")
    for table in TABLES:
        rows = db.execute(f"SELECT * FROM {table}").fetchall()
        actual = {r["name"]: {k: r[k] for k in r.keys() if k not in MANAGED} for r in rows}
        if actual != {r["name"]: r for r in data[table]}:
            raise ValueError(f"{table} 与快照不一致")
        if any(r["is_enabled"] != 1 for r in rows):
            raise ValueError(f"{table} 存在未启用记录")
    if db.execute("SELECT 1 FROM covenants WHERE is_bannable != 1").fetchone():
        raise ValueError("盟约初始可禁用状态异常")
    pairs = db.execute("""
        SELECT o.name, c.name FROM operator_covenants oc
        JOIN operators o ON o.id = oc.operator_id
        JOIN covenants c ON c.id = oc.covenant_id
    """)
    expected = [(r["operator_name"], r["covenant_name"]) for r in data["operator_covenants"]]
    if sorted(map(tuple, pairs)) != sorted(expected):
        raise ValueError("干员与盟约关联不一致")
    if {name for name, _ in expected} != {r["name"] for r in data["operators"]}:
        raise ValueError("存在缺少盟约的干员")


def main() -> None:
    if DATABASE.exists():
        raise SystemExit(f"已存在，拒绝覆盖：{DATABASE}")
    data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DATABASE.parent) as temp:
        staging = Path(temp) / DATABASE.name
        staging.touch()
        with closing(connect(staging)) as db, db:
            apply_migrations(db, initialize=True)
            seed(db, data)
            verify(db, data)
        # 同文件系统原子发布，若已有同名文件则失败。
        DATABASE.hardlink_to(staging)
    print(f"已创建并校验 {DATABASE}")


if __name__ == "__main__":
    main()
