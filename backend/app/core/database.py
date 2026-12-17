import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATABASE = ROOT / "data/database/stronghold.db"


def connect(path: Path = DATABASE) -> sqlite3.Connection:
    # 每个请求独享一个连接。FastAPI 的同步依赖和路由可能在不同工作线程中执行。
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, check_same_thread=False)
    db.execute("PRAGMA foreign_keys = ON")
    db.row_factory = sqlite3.Row
    return db
