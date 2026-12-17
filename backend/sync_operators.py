"""从本地全量干员快照追加新干员。默认仅预览，--apply 备份后写入。"""
import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from app.core.database import ROOT, connect
from app.services.build_transfer import backup
from snapshot import SNAPSHOT, insert_operators


def additions(db, rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("快照缺失或为空，请重新采集全量干员")
    existing = dict(db.execute("SELECT char_id,name FROM operator_catalog"))
    names = set(existing.values())
    seen, pending = set(), []
    for row in rows:
        fields = ("char_id", "name", "icon_path", "profession", "subprofession", "nation", "faction")
        if not isinstance(row, dict) or any(not isinstance(row.get(k), str) for k in fields):
            raise ValueError("快照字段缺失或类型错误")
        key, name = row["char_id"], row["name"]
        if not key.strip() or not name.strip() or key in seen:
            raise ValueError(f"干员标识重复或为空，请核对 {name} {key}")
        seen.add(key)
        if key in existing:
            if existing[key] != name:
                raise ValueError(f"{key} 原名 {existing[key]}，新名 {name}，请人工核对")
            continue
        if name in names:
            raise ValueError(f"干员名称冲突，请核对 {name}")
        icon = Path(row["icon_path"])
        assets = (ROOT / "assets").resolve()
        if icon.is_absolute() or not (assets / icon).resolve().is_relative_to(assets) or not (assets / icon).is_file():
            raise ValueError(f"请补齐 {name} 的头像")
        names.add(name)
        pending.append(row)
    return pending


def sync(db, rows, apply=False):
    db.execute("BEGIN IMMEDIATE" if apply else "BEGIN")
    pending = additions(db, rows)
    print(f"待新增 {len(pending)} 名干员")
    for row in pending:
        print(row["name"], row["char_id"])
    if not pending or not apply:
        return
    print("已备份至 data/backups/" + backup(db))
    insert_operators(db, pending)
    print(f"已新增 {len(pending)} 名干员")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="确认追加到本地数据库")
    args = parser.parse_args()
    try:
        data = json.loads(SNAPSHOT.with_name("assist_operators.json").read_text(encoding="utf-8"))
        with closing(connect()) as connection, connection:
            sync(connection, data["operators"], args.apply)
    except (OSError, KeyError, ValueError, sqlite3.Error) as exc:
        raise SystemExit(f"同步失败，{exc}") from exc
