"""采集 PRTS 干员一览，生成独立的外援候选资料，不改动卫戍协议数据库。"""
import hashlib
import json
import re
import struct
import zlib
from argparse import ArgumentParser
from pathlib import Path
from urllib.parse import quote

from bs4 import BeautifulSoup
from requests import RequestException

from utils.storage import fetch, save, session

ROOT = Path(__file__).resolve().parents[1]
PAGE = "https://prts.wiki/w/干员一览"
RAW = ROOT / "data/raw/assist_operators.html"
OUTPUT = ROOT / "data/processed/assist_operators.json"
ASSETS = ROOT / "assets"


def portrait_url(name: str) -> str:
    filename = f"头像_{name}.png".replace(" ", "_")
    # MediaWiki 按文件名 MD5 前两位组织上传目录。
    key = hashlib.md5(filename.encode(), usedforsecurity=False).hexdigest()
    return f"https://media.prts.wiki/{key[0]}/{key[:2]}/{quote(filename)}"


def parse(html: bytes) -> list[dict]:
    page = BeautifulSoup(html, "lxml", from_encoding="utf-8")
    rows = []
    names, ids = set(), set()
    for tag in page.select("#mw-content-text [data-zh][data-char-id]"):
        name, char_id = tag["data-zh"].strip(), tag["data-char-id"].strip()
        if not name or re.search(r'[/\\:*?"<>|\x00-\x1f]', name) or not char_id:
            raise ValueError(f"干员标识异常：{name!r} {char_id!r}")
        if name in names or char_id in ids:
            raise ValueError(f"重复干员：{name} {char_id}")
        names.add(name)
        ids.add(char_id)
        rows.append(dict(char_id=char_id, name=name, profession=tag["data-profession"],
                         subprofession=tag["data-subprofession"], nation=tag.get("data-nation", ""),
                         faction=tag.get("data-ingame-faction", ""), icon_url=portrait_url(name)))
    if not rows:
        raise ValueError("未找到干员一览数据")
    return rows


def valid(data: bytes) -> bool:
    """检查尺寸和每个 PNG 数据块，损坏的缓存可由 --resume 补齐。"""
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or data[12:16] != b"IHDR":
        return False
    if data[16:24] != struct.pack(">II", 180, 180):
        return False
    pos = 8
    pixels = False
    while pos + 12 <= len(data):
        length = int.from_bytes(data[pos:pos + 4], "big")
        end = pos + 12 + length
        if end > len(data):
            return False
        chunk = data[pos + 4:end - 4]
        if zlib.crc32(chunk) != int.from_bytes(data[end - 4:end], "big"):
            return False
        if chunk[:4] == b"IEND":
            return pixels and length == 0 and end == len(data)
        if chunk[:4] == b"IDAT":
            pixels = True
        pos = end
    return False


def download(client, url: str) -> bytes:
    data = fetch(client, url, image=True)
    # 少数干员（如凯尔希）原图为 256 像素，使用站点生成的标准缩略图。
    if len(data) >= 24:
        width, height = struct.unpack(">II", data[16:24])
        if width == height and width > 180:
            filename = url.rsplit("/", 1)[1]
            thumb = url.replace("media.prts.wiki/", "media.prts.wiki/thumb/") + "/180px-" + filename
            data = fetch(client, thumb, image=True)
    if not valid(data):
        raise ValueError("头像尺寸或格式不符")
    return data


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fetch", action="store_true", help="更新名单并补齐头像")
    mode.add_argument("--resume", action="store_true", help="用已有名单补齐头像")
    mode.add_argument("--offline", action="store_true", help="仅使用本地文件")
    args = parser.parse_args()
    errors = []
    reused = downloaded = 0
    with session() as client:
        html = fetch(client, PAGE) if args.fetch else RAW.read_bytes()
        rows = parse(html)
        if args.fetch:
            save(RAW, html)
        print(f"干员一览共 {len(rows)} 条", flush=True)
        for row in rows:
            name = row["name"]
            shared = ASSETS / "operators" / f"{name}.png"
            path = ASSETS / "assist_operators" / f"{name}.png"
            if shared.is_file() and valid(shared.read_bytes()):
                path = shared
                reused += 1
            elif not path.is_file() or not valid(path.read_bytes()):
                try:
                    if args.offline:
                        raise ValueError("本地头像缺失或损坏")
                    data = download(client, row["icon_url"])
                    save(path, data)
                    downloaded += 1
                    if downloaded % 25 == 0:
                        print(f"已下载 {downloaded} 张", flush=True)
                except (RequestException, ValueError) as exc:
                    errors.append(name)
                    print(f"{name}：{exc}", flush=True)
                    continue
            row["icon_path"] = path.relative_to(ASSETS).as_posix()
    if errors:
        raise SystemExit(f"未发布快照，待补齐 {len(errors)} 张：{'、'.join(errors)}")
    snapshot = dict(source_url=PAGE, operators=rows)
    save(OUTPUT, (json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n").encode())
    print(f"已保存 {OUTPUT}，复用常规头像 {reused} 张，本次下载 {downloaded} 张")


if __name__ == "__main__":
    main()
