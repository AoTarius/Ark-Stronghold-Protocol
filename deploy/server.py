"""Sent via SSH to Ubuntu, executed as ubuntu. No permanent helper installation."""
import fcntl
import json
import os
import re
import signal
import socket
import sqlite3
import subprocess as sp
import sys
import tarfile
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path

ROOT = Path("/opt/ark-stronghold")
CURRENT = ROOT / "current"
SHARED = ROOT / "shared"
DB = SHARED / "data/database/stronghold.db"
SERVICE = "ark-stronghold"
SITE = "localhost"
VERSION = r"v[0-9]+\.[0-9]+\.[0-9]+"


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def log(message):
    line = datetime.now().astimezone().isoformat() + " " + message
    print(line, flush=True)
    with (ROOT / "logs/deploy.log").open("a") as out:
        print(line, file=out)


def database():
    return closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True, timeout=5))


def backup():
    folder = SHARED / "data/backups"
    folder.mkdir(exist_ok=True, mode=0o700)
    path = folder / datetime.now().strftime("before-release-%Y%m%d-%H%M%S-%f.db")
    path.touch(mode=0o600, exist_ok=False)
    with database() as source, closing(sqlite3.connect(path)) as dest:
        source.backup(dest)
        require(dest.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "备份完整性检查失败")
    log("已备份并校验 " + str(path))


def schema(release):
    return {p.name: p.read_bytes() for p in (release / "backend/migrations").glob("*.sql")}


def validate(release, previous):
    require(release.is_dir() and not release.is_symlink(), "版本目录不存在或为链接")
    require((release / "VERSION").read_text().strip() == release.name, "版本记录不一致")
    for name in ("assets", "data"):
        require((release / name).resolve(strict=True) == (SHARED / name).resolve(strict=True),
                "共享目录不匹配 " + name)
    for entry in ("frontend/dist/index.html", "admin/dist/index.html", "backend/.venv/bin/uvicorn"):
        require((release / entry).stat().st_size > 0, "文件为空 " + entry)
    migrations = schema(release)
    with database() as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
    require(version > 0 and version == len(migrations) and migrations == schema(previous),
            "数据库结构或迁移文件有变化，已停止。请单独安排数据库迁移。")


def fetch(port, path, proxy=False, expected=200):
    cmd = ["curl", "--noproxy", "*", "-sS", "--max-time", "5", "-w", "\n%{http_code}"]
    if proxy:
        cmd += ["-H", "Host: " + SITE]
    result = sp.check_output(cmd + [f"http://127.0.0.1:{port}{path}"])
    body, code = result.rsplit(b"\n", 1)
    require(int(code) == expected, f"{path} 返回 {code.decode()}，预期 {expected}")
    return body


def check(release, port=8000, process=None):
    for _ in range(50):
        if process:
            require(process.poll() is None, "临时服务启动失败")
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                break
        except OSError:
            time.sleep(0.2)
    for path, folder in (("/", "frontend"), ("/admin/", "admin")):
        require(fetch(port, path) == (release / folder / "dist/index.html").read_bytes(), path + " 页面不匹配")
    options = json.loads(fetch(port, "/api/planner/options"))
    require("covenants" in options and "strategies" in options, "推荐接口响应异常")
    if not process:
        pid = sp.check_output(["systemctl", "show", SERVICE, "-p", "MainPID", "--value"], text=True).strip()
        require(Path(f"/proc/{pid}/cwd").resolve() == release / "backend", "运行进程与 current 不一致")
        fetch(80, "/", True)
        fetch(80, "/api/planner/options", True)
        for path in ("/admin/", "/api/admin"):
            fetch(80, path, True, 404)
    print(f"{release.name} 端口 {port} 验证通过", flush=True)


def preview(release):
    backend = release / "backend"
    with sp.Popen([str(backend / ".venv/bin/uvicorn"), "app.main:app",
                   "--host", "127.0.0.1", "--port", "18081"], cwd=backend) as process:
        try:
            check(release, 18081, process)
        finally:
            process.terminate()


def install(dest, commit):
    require(re.fullmatch("[a-f0-9]{40}", commit), "提交号格式错误")
    dest.mkdir()
    with tarfile.open(fileobj=sys.stdin.buffer, mode="r|gz") as archive:
        for item in archive:
            require(item.isfile() and item.name.startswith(("admin/dist/", "frontend/dist/", "backend/"))
                    and ".." not in Path(item.name).parts, "发布包包含非程序文件")
            archive.extract(item, dest, filter="data")
    for name in ("assets", "data"):
        (dest / name).symlink_to("../../shared/" + name)
    (dest / "VERSION").write_text(dest.name + "\n")
    (dest / "REVISION").write_text(commit + "\n")
    sp.run([str(Path.home() / ".local/bin/uv"), "sync", "--locked"],
           cwd=dest / "backend", stdin=sp.DEVNULL, check=True)


def activate(dest):
    link = ROOT / f".current-{os.getpid()}"
    link.symlink_to("releases/" + dest.name)
    link.replace(CURRENT)
    sp.run(["sudo", "-n", "systemctl", "restart", SERVICE], check=True, timeout=90)
    check(dest)


def change(action, version, commit, previous):
    require(re.fullmatch(VERSION, version), "版本号无效")
    dest = ROOT / "releases" / version
    require(dest != previous, "当前已运行此版本")
    fresh = action == "deploy"
    if fresh:
        require(not os.path.lexists(dest), "版本已存在，请用 rollback 切换或发布新标签")
        check(previous)
    log(f"{action} {previous.name} -> {version} {commit}")
    try:
        if fresh:
            install(dest, commit)
        validate(dest, previous)
        backup()
        preview(dest)
    except BaseException:
        if fresh and dest.is_dir() and not dest.is_symlink():
            dest.rename(ROOT / "logs" / (version + ".failed-" + str(time.time_ns())))
        log("准备失败，保留原版本 " + previous.name)
        raise
    try:
        activate(dest)
    except BaseException:
        print("切换失败，尝试恢复 " + previous.name, file=sys.stderr)
        validate(previous, dest)
        activate(previous)
        log("已恢复 " + previous.name)
        raise
    log("上线并验证通过 " + version)


def main(action, version, commit):
    # Lock the directory itself. Read-only commands never create a server file.
    fd = os.open(ROOT / "releases", os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        previous = CURRENT.resolve(strict=True)
        require(CURRENT.is_symlink() and previous.parent == ROOT / "releases", "current 路径异常")
        if action == "versions":
            for entry in sorted(previous.parent.iterdir()):
                if entry.is_dir() and re.fullmatch(VERSION, entry.name):
                    print("*" if entry == previous else " ", entry.name)
        elif action == "status":
            print("当前版本", previous.name, (previous / "REVISION").read_text().strip(), flush=True)
            sp.run(["systemctl", "is-active", SERVICE], check=True)
            sp.run(["systemctl", "is-enabled", SERVICE], check=True)
            with database() as db:
                print("数据库结构 v" + str(db.execute("PRAGMA user_version").fetchone()[0]))
        elif action == "check":
            check(previous)
        elif action == "backup":
            backup()
        elif action in ("deploy", "rollback"):
            change(action, version, commit, previous)
        else:
            raise ValueError("未知操作")
    finally:
        os.close(fd)


if __name__ == "__main__":
    signal.signal(signal.SIGHUP, signal.default_int_handler)
    try:
        SITE = sys.argv[4]
        main(*sys.argv[1:4])
    except BlockingIOError:
        sys.exit("其他部署操作正在执行，请稍后再试。")
    except (OSError, RuntimeError, ValueError, sqlite3.Error, sp.SubprocessError) as exc:
        sys.exit("操作失败，请执行 npm run server:status 和 npm run server:check。详情 " + str(exc))
