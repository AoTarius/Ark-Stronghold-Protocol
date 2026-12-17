"""备份已有 SQLite 数据库，按顺序应用尚未执行的结构迁移。"""

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from app.core.database import DATABASE, ROOT, connect
from snapshot import SNAPSHOT, import_operators, insert_catalog, restore_assists

MIGRATIONS = sorted(Path(__file__).with_name("migrations").glob("[0-9][0-9][0-9]_*.sql"))


def apply_migrations(db: sqlite3.Connection, *, initialize: bool = False) -> None:
    """迁移成功后由调用方提交，以便首次建库和数据导入共用事务。"""
    current = db.execute("PRAGMA user_version").fetchone()[0]
    if not initialize and current == 0:
        raise ValueError("无法识别数据库版本，未执行迁移")
    if current > len(MIGRATIONS):
        raise ValueError("数据库版本高于本地迁移版本")
    pending = MIGRATIONS[current:]
    if not pending:
        print(f"数据库已是最新结构 v{current}")
        return

    if not initialize:
        folder = ROOT / "data/backups"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        target = folder / f"{DATABASE.stem}-v{current}-{stamp}.db"
        target.touch(mode=0o600, exist_ok=False)
        with closing(sqlite3.connect(target)) as backup:
            db.backup(backup)
            if backup.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("备份完整性检查失败")
        print(f"已备份：{target}")

    sql = "\n".join(path.read_text(encoding="utf-8") for path in pending)
    db.executescript("BEGIN IMMEDIATE;\n" + sql)
    if not initialize and current < 4:
        # 仅在首次升级时填充新表，后续管理员修改由版本发布维护。
        insert_catalog(db, "equipment", json.loads(SNAPSHOT.read_text(encoding="utf-8")))
    if not initialize and current < 6:
        import_operators(db)
        restore_assists(db)
    if db.execute("PRAGMA user_version").fetchone()[0] != len(MIGRATIONS):
        raise ValueError("迁移版本不匹配")
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("数据库完整性检查失败")
    if db.execute("PRAGMA foreign_key_check").fetchall():
        raise ValueError("外键校验失败")


if __name__ == "__main__":
    with closing(connect()) as connection, connection:
        apply_migrations(connection)
    print("数据库结构检查通过")
