"""Run from the Mac. Only the release bundle travels over SSH."""
import argparse
import os
import re
import shlex
import subprocess as sp
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HOST = os.getenv("ARK_SSH_HOST", "lighthouse")
SSH = ["ssh", "-T", "-o", "ConnectTimeout=10", "-o", "BatchMode=yes"]
VERSION = r"v[0-9]+\.[0-9]+\.[0-9]+"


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


def remote(action, version="", commit="", stream=sp.DEVNULL):
    site = os.getenv("ARK_SITE_HOST")
    if not site:
        config = sp.check_output(["ssh", "-T", "-G", HOST], text=True, stdin=sp.DEVNULL)
        site = next(line.split()[1] for line in config.splitlines() if line.startswith("hostname "))
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", site):
        raise SystemExit("请用 ARK_SITE_HOST 指定站点域名或 IPv4 地址")
    command = shlex.join(["python3", "-c", (HERE / "server.py").read_text(), action, version, commit, site])
    sp.run([*SSH, HOST, command], stdin=stream, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices="deploy rollback versions status backup admin logs check".split())
    parser.add_argument("version", nargs="?")
    parser.add_argument("--dry-run", action="store_true", help="仅在本机构建和测试")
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
    if args.dry_run and action != "deploy":
        parser.error("--dry-run 仅用于 deploy")
    if action == "admin":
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
    except sp.CalledProcessError as error:
        sys.exit(f"命令未完成（退出码 {error.returncode}）。请检查上方输出，切换后可用 npm run server:status 核实。")
