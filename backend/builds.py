"""Export, validate or restore portable builds from the project root."""
import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.core.database import ROOT, connect
from app.services.build_transfer import execute, export_file, plan

DEFAULT = ROOT / "data/seeds/builds.json"


def main():
    parser = argparse.ArgumentParser(description="玩法 JSON 导入导出")
    parser.add_argument("command", choices=["export", "check", "import"])
    parser.add_argument("--file", type=Path, default=DEFAULT)
    parser.add_argument("--mode", choices=["skip", "overwrite", "copy"], default="skip")
    args = parser.parse_args()
    path = args.file.resolve()
    if path.suffix.lower() != ".json":
        parser.error("请指定 .json 文件")
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE" if args.command == "import" else "BEGIN")
        if db.execute("PRAGMA user_version").fetchone()[0] < 7:
            parser.error("请先执行数据库迁移至 v7")
        if args.command == "export":
            doc = export_file(db)
            if not doc["builds"] and path.exists():
                parser.error("当前无玩法，拒绝覆盖已有文件")
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
                json.dump(doc, tmp, ensure_ascii=False, indent=2)
                tmp.write("\n")
            Path(tmp.name).replace(path)
            print(f"已导出 {len(doc['builds'])} 条玩法至 {path}")
            return
        doc = json.loads(path.read_text(encoding="utf-8-sig"))
        report, actions = plan(db, doc, args.mode)
        print("共 {total} 条，预计新增 {created}，覆盖 {updated}，跳过 {skipped}".format(**report))
        for issue in report["issues"]:
            print("第 {index} 条「{name}」{reason}".format(**issue))
        if report["issues"]:
            raise ValueError("校验失败，未写入")
        if args.command == "import":
            execute(db, None, report, actions)
            if "backup" in report:
                print("已备份至 data/backups/" + report["backup"])
    if args.command == "import":
        print(f"导入完成，写入 {len(actions)} 条玩法")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sqlite3.Error) as exc:
        raise SystemExit(f"操作失败，{exc}") from exc
