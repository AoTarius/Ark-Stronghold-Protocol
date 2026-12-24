"""Sent via SSH to Ubuntu, executed as ubuntu. No permanent helper installation."""
import fcntl
import hashlib
import json
import os
import re
import signal
import shutil
import socket
import sqlite3
import subprocess as sp
import sys
import tarfile
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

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


def database(path=None):
    return closing(sqlite3.connect((path or DB).as_uri() + "?mode=ro", uri=True, timeout=5))


def backup(prefix="before-release"):
    folder = SHARED / "data/backups"
    folder.mkdir(exist_ok=True, mode=0o700)
    path = folder / datetime.now().strftime(prefix + "-%Y%m%d-%H%M%S-%f.db")
    path.touch(mode=0o600, exist_ok=False)
    with database() as source, closing(sqlite3.connect(path)) as dest:
        source.backup(dest)
        require(dest.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "备份完整性检查失败")
    log("已备份并校验 " + str(path))
    return path


TABLES = {"builds": "玩法", "operators": "局内干员", "operator_catalog": "干员总表",
          "equipment": "装备", "covenants": "盟约", "strategies": "策略",
          "admins": "管理员", "versions": "资料版本", "change_logs": "操作记录"}


def db_report(path):
    with database(path) as db:
        db.execute("BEGIN")
        require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "数据库完整性检查失败")
        require(db.execute("PRAGMA foreign_key_check").fetchone() is None, "数据库存在失效的外键引用")
        definitions = db.execute("SELECT type,name,sql FROM sqlite_master ORDER BY type,name").fetchall()
        return {
            "version": db.execute("PRAGMA user_version").fetchone()[0],
            "schema": hashlib.sha256(json.dumps(definitions).encode()).hexdigest(),
            "counts": {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in TABLES},
            "enabled_admins": db.execute("SELECT count(*) FROM admins WHERE is_enabled=1").fetchone()[0],
        }


def compatible(source, live):
    require(source["version"] == live["version"] > 0 and source["schema"] == live["schema"],
            "数据库版本或表结构不同，已停止。请先核对数据库迁移。")
    require(source["enabled_admins"] > 0 or not live["enabled_admins"], "本地没有可用管理员，已停止。")


def restore_from(path):
    # SQLite owns the write transaction and journal, including when restoring a backup.
    with database(path) as src, closing(sqlite3.connect(DB.as_uri() + "?mode=rw", uri=True)) as dst:
        src.backup(dst)


def service(action):
    sp.run(["sudo", "-n", "systemctl", action, SERVICE], check=True, timeout=90)


def replace_database(release, digest, stream):
    require(re.fullmatch("[0-9a-f]{64}", digest), "缺少快照校验值")
    require((release / "data/database/stronghold.db").samefile(DB), "当前服务未使用共享数据库")
    with TemporaryDirectory(dir=DB.parent) as tmp:
        incoming = Path(tmp) / "incoming.db"
        with incoming.open("xb") as out:
            shutil.copyfileobj(stream, out)
        require(hashlib.sha256(incoming.read_bytes()).hexdigest() == digest, "上传不完整，未替换数据库")
        source = db_report(incoming)
        compatible(source, db_report(DB))
        check(release)
        saved = None
        try:
            service("stop")
            saved = backup("before-database")
            compatible(source, db_report(saved))
            restore_from(incoming)
            require(db_report(DB) == source, "写入后校验失败")
            service("start")
            check(release)
        except BaseException:
            if saved:
                service("stop")
                restore_from(saved)
                require(db_report(DB) == db_report(saved), "恢复校验失败，请检查备份 " + str(saved))
            service("start")
            check(release)
            log("数据库同步失败，原库已保留或恢复")
            raise
        log("共享数据库已全量替换并验证，程序版本保持 " + release.name)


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


def fetch(port, path, *, expected=200, redirect=None):
    cmd = ["curl", "--disable", "--noproxy", "*", "-sS", "--max-time", "5",
           "-w", "\n%{http_code}\n%{redirect_url}"]
    if port in (80, 443):
        # 只把连接指向本机，保留真实站点名称用于 Host 和 TLS 证书校验。
        scheme = "https" if port == 443 else "http"
        cmd += ["--connect-to", f"{SITE}:{port}:127.0.0.1:{port}"]
        url = f"{scheme}://{SITE}{path}"
    else:
        url = f"http://127.0.0.1:{port}{path}"
    body, code, target = sp.check_output(cmd + [url]).rsplit(b"\n", 2)
    require(int(code) == expected, f"端口 {port} {path} 返回 {code.decode()}，预期 {expected}")
    if redirect is not None:
        require(target == redirect.encode(), f"{path} 未跳转到预期的 HTTPS 地址")
    return body


def check_nginx(release):
    for path in ("/", "/api/planner/options", "/builds/1?from=check"):
        fetch(80, path, expected=308, redirect=f"https://{SITE}{path}")
    require(fetch(443, "/") == (release / "frontend/dist/index.html").read_bytes(), "HTTPS 玩家端页面不匹配")
    check_options(443)
    for port in (80, 443):
        for path in ("/admin/", "/api/admin", "/docs", "/redoc", "/openapi.json"):
            fetch(port, path, expected=404)


def check_options(port):
    options = json.loads(fetch(port, "/api/planner/options"))
    require("covenants" in options and "strategies" in options, "推荐接口响应异常")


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
    check_options(port)
    if not process:
        pid = sp.check_output(["systemctl", "show", SERVICE, "-p", "MainPID", "--value"], text=True).strip()
        require(Path(f"/proc/{pid}/cwd").resolve() == release / "backend", "运行进程与 current 不一致")
        check_nginx(release)
        print("Nginx HTTP 跳转、HTTPS 证书、页面、推荐接口和访问限制验证通过", flush=True)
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
        elif action in ("database-report", "database-replace"):
            validate(previous, previous)
            if action == "database-report":
                print(json.dumps(db_report(DB)))
            else:
                replace_database(previous, commit, sys.stdin.buffer)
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
