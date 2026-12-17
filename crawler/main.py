import json
from argparse import ArgumentParser
from pathlib import Path

from requests import RequestException

from sources.prts.parser import URLS, parse
from utils.storage import fetch, save, session

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SNAPSHOT = ROOT / "data" / "processed" / "prts.json"
ASSETS = ROOT / "assets"


def main() -> None:
    parser = ArgumentParser(description="采集 PRTS 卫戍协议·规程资料，不写入数据库")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--fetch", action="store_true", help="下载四个报告并更新 HTML 缓存")
    source.add_argument("--offline", action="store_true", help="仅解析本地 HTML，全程不联网")
    source.add_argument("--fetch-equipment", action="store_true", help="仅更新装备页面，其余使用缓存")
    icons = parser.add_mutually_exclusive_group()
    icons.add_argument("--icons", action="store_true", help="补齐缺少的图标")
    icons.add_argument("--refresh-icons", action="store_true", help="重新下载全部图标")
    args = parser.parse_args()
    if args.offline and (args.icons or args.refresh_icons):
        parser.error("离线模式无法下载图标")

    with session() as client:
        pages = {}
        for kind, url in URLS.items():
            path = RAW / f"{kind}.html"
            download = args.fetch or (args.fetch_equipment and kind == "equipment")
            print(f"{'下载' if download else '读取'} {kind}", flush=True)
            if download:
                save(path, fetch(client, url))
            pages[kind] = path.read_bytes()

        report = parse(pages)
        for kind, rows in report.records.items():
            print(f"{kind}: {len(rows)}")

        if args.icons or args.refresh_icons:
            for relative, url in report.icons.items():
                path = ASSETS / relative
                if not args.refresh_icons and path.is_file() and path.stat().st_size:
                    continue
                print(f"下载 {relative}", flush=True)
                save(path, fetch(client, url, image=True))

    # 所有表和关联一起发布。可选的图片下载失败时也保留旧快照。
    snapshot = {**report.records, "icons": report.icons}
    data = json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n"
    save(SNAPSHOT, data.encode("utf-8"))
    print(f"已保存 {SNAPSHOT}")


if __name__ == "__main__":
    try:
        main()
    except (RequestException, OSError, ValueError, IndexError) as error:
        raise SystemExit(f"采集失败，未发布新快照：{error}") from error
