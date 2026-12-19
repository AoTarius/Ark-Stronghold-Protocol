"""Run from the Mac. Program, images and database are managed separately."""
import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import sqlite3
import subprocess as sp
import sys
import tarfile
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import server

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HOST = os.getenv("ARK_SSH_HOST", "lighthouse")
SSH = ["ssh", "-T", "-o", "ConnectTimeout=10", "-o", "BatchMode=yes"]
VERSION = r"v[0-9]+\.[0-9]+\.[0-9]+"
ASSET_GROUPS = ("operators", "assist_operators", "covenants", "equipment", "strategies", "traits")


def sync_assets(source, destination, dry_run):
    if not shutil.which("rsync"):
        raise SystemExit("本机缺少 rsync，请先安装后再同步素材。")
    if not source.is_dir() or source.is_symlink():
        raise SystemExit("请检查项目根目录下的 assets 文件夹。")
    files = []
    for group in ASSET_GROUPS:
        folder = source / group
        if folder.is_symlink():
            continue
        for path in sorted(folder.glob("*.png")):
            if path.name.startswith(".") or path.is_symlink() or not path.is_file():
                continue
            if not path.stat().st_size:
                raise SystemExit(f"图片为空，请重新采集后再同步：{path}")
            files.append(os.fsencode(path.relative_to(source)) + b"\0")
    if not files:
        raise SystemExit("没有找到可同步的游戏 PNG 图片，请检查 assets 目录。")
    mode = "预览（不会写入服务器）" if dry_run else "仅补传缺失的图片"
    print(f"{mode}，本地共 {len(files)} 张，目标 {destination}", flush=True)
    # Use a NUL-separated list for Chinese names, spaces and shell metacharacters.
    cmd = ["rsync", "-8i", "--ignore-existing", "--from0", "--files-from=-",
           "-e", shlex.join(SSH)]
    if dry_run:
        cmd.append("--dry-run")
    result = sp.run([*cmd, str(source) + "/", destination], input=b"".join(files),
                    stdout=sp.PIPE, check=True)
    lines = result.stdout.decode(errors="replace").splitlines()
    for line in lines:
        print(line)
    count = sum(line.startswith((">f", "<f")) for line in lines)
    print(f"{'待补传' if dry_run else '已补传'} {count} 张图片。已有文件保持不变。")


def git(*args):
    return sp.check_output(["git", *args], cwd=ROOT, text=True).strip()


def revision(version):
    if git("status", "--porcelain"):
        raise SystemExit("工作区有未提交的修改。请先检查 git status。")
    if not version:
        return git("rev-parse", "HEAD")
    ref = "refs/tags/" + version
    if not git("tag", "--list", version):
        raise SystemExit("找不到本地标签 " + version)
    commit = git("rev-parse", "--verify", ref + "^{commit}")
    if commit != git("rev-parse", "HEAD"):
        raise SystemExit("标签没有指向当前提交，请核对 git log -1 和 git show " + version)
    return commit


def bundle(work, archive):
    # Allowlist files so a developer's database, .env and virtualenv stay local.
    with tarfile.open(archive, "x:gz") as out:
        for folder in ("frontend/dist", "admin/dist", "backend"):
            for path in sorted((work / folder).rglob("*")):
                rel = path.relative_to(work)
                if path.is_symlink() or any(x in rel.parts for x in (".venv", "__pycache__", "tests")):
                    continue
                if folder == "backend" and path.suffix not in (".py", ".sql") and path.name not in (
                    "pyproject.toml", "uv.lock", ".python-version"
                ):
                    continue
                if path.is_file():
                    out.add(path, arcname=str(rel), recursive=False)


def build(commit, tmp):
    work = tmp / "src"
    work.mkdir()
    # Build exactly the tracked source without replacing local node_modules or dist.
    sp.run(["git", "archive", "--output=" + str(tmp / "src.tar"), commit], cwd=ROOT, check=True)
    sp.run(["tar", "-xf", str(tmp / "src.tar")], cwd=work, check=True)
    for cmd in (["npm", "ci"], ["npm", "run", "build"],
                ["uv", "run", "--directory", "backend", "--locked", "python",
                 "-m", "unittest", "discover", "-s", "tests"]):
        sp.run(cmd, cwd=work, check=True)
    archive = tmp / "release.tar.gz"
    bundle(work, archive)
    return archive


def remote(action, version="", commit="", stream=sp.DEVNULL, capture=False):
    site = os.getenv("ARK_SITE_HOST")
    if not site:
        config = sp.check_output(["ssh", "-T", "-G", HOST], text=True, stdin=sp.DEVNULL)
        site = next(line.split()[1] for line in config.splitlines() if line.startswith("hostname "))
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", site):
        raise SystemExit("请用 ARK_SITE_HOST 指定站点域名或 IPv4 地址")
    command = shlex.join(["python3", "-c", (HERE / "server.py").read_text(), action, version, commit, site])
    return sp.run([*SSH, HOST, command], stdin=stream, stdout=sp.PIPE if capture else None, check=True).stdout


def sync_database(path, dry_run):
    print(f"全量替换{'预览' if dry_run else ''}：Mac → {HOST} 的共享数据库", flush=True)
    with TemporaryDirectory() as folder:
        snapshot = Path(folder) / "local.db"
        with server.database(path) as src, closing(sqlite3.connect(snapshot)) as dst:
            src.backup(dst)
        local = server.db_report(snapshot)
        live = json.loads(remote("database-report", capture=True))
        print(f"结构版本：本地 v{local['version']}，线上 v{live['version']}")
        print("记录数（本地 / 线上，含停用记录）")
        for table, label in server.TABLES.items():
            print(f"  {label}  {local['counts'][table]} / {live['counts'][table]}")
        server.compatible(local, live)
        print("完整性、外键和表结构检查通过。数量相同也可能存在内容差异。")
        if dry_run:
            print("预览结束，未上传数据库、停服或更改线上数据。")
            return
        print("将短暂停服并备份原库。本地快照将覆盖线上所有数据，包括管理员账号、密码、草稿和操作记录。")
        if not sys.stdin.isatty() or input(f"确认替换 {HOST} 的数据库请输入 REPLACE，其他输入取消：") != "REPLACE":
            raise SystemExit("已取消，未上传数据库。")
        digest = hashlib.sha256(snapshot.read_bytes()).hexdigest()
        with snapshot.open("rb") as stream:
            remote("database-replace", commit=digest, stream=stream)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices="deploy rollback versions status backup admin logs check assets database".split())
    parser.add_argument("version", nargs="?")
    parser.add_argument("--dry-run", action="store_true", help="仅演练发布或预览素材、数据库同步")
    args = parser.parse_args()
    action, version = args.action, args.version
    if os.environ.get("npm_config_dry_run") == "true":
        args.dry_run = True
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", HOST):
        parser.error("ARK_SSH_HOST 请使用 SSH 别名")
    if action == "deploy" and args.dry_run and not version:
        version = ""
    elif action in ("deploy", "rollback"):
        if not re.fullmatch(VERSION, version or ""):
            parser.error("请指定版本，例如 npm run " + action + " -- v1.0.1")
    elif version:
        parser.error("此命令无需版本号")
    if args.dry_run and action not in ("deploy", "assets", "database"):
        parser.error("--dry-run 仅用于 deploy、assets 或 database")
    if action == "database":
        sync_database(ROOT / "data/database/stronghold.db", args.dry_run)
    elif action == "assets":
        sync_assets(ROOT / "assets", HOST + ":/opt/ark-stronghold/shared/assets/", args.dry_run)
    elif action == "admin":
        print("保持窗口开启，在浏览器访问 http://127.0.0.1:18000/admin/ ，按 Ctrl+C 退出。", flush=True)
        sp.run([*SSH, "-N", "-o", "ExitOnForwardFailure=yes", "-L",
                "127.0.0.1:18000:127.0.0.1:8000", HOST], check=True)
    elif action == "logs":
        sp.run([*SSH, HOST, "sudo -n journalctl -u ark-stronghold -n 50 -f --no-pager"], check=True)
    elif action == "deploy":
        commit = revision(version)
        with TemporaryDirectory() as folder:
            archive = build(commit, Path(folder))
            if args.dry_run:
                print("本地演练通过，未连接服务器。", version, commit)
                return
            with archive.open("rb") as stream:
                remote(action, version, commit, stream)
    else:
        remote(action, version or "")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except (RuntimeError, sqlite3.Error, OSError, ValueError) as error:
        sys.exit(f"检查失败：{error}")
    except sp.CalledProcessError as error:
        sys.exit(f"命令未完成（退出码 {error.returncode}）。请检查上方输出，切换后可用 npm run server:status 核实。")
