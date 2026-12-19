"""Read deployment metadata from the running release, never a different target."""
import re
import sqlite3
import subprocess
from pathlib import Path

from app.core.database import ROOT


def metadata(root: Path, name: str, pattern: str) -> str | None:
    try:
        value = (root / name).read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return None
    return value if re.fullmatch(pattern, value) else None


def system_info(db: sqlite3.Connection, root: Path = ROOT) -> dict:
    version = metadata(root, "VERSION", r"v[0-9]+\.[0-9]+\.[0-9]+")
    revision = metadata(root, "REVISION", r"[0-9a-f]{40}")
    environment = "unknown"
    if root.parent.name == "releases":
        current = root.parent.parent / "current"
        environment = "production" if current.resolve() == root else "preview"
    elif (root / ".git").exists():
        environment = "development"
        try:
            revision = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=root, text=True, timeout=2,
                stderr=subprocess.DEVNULL,
            ).strip()
        except (OSError, subprocess.SubprocessError):
            revision = None
    return {
        "version": version,
        "revision": revision,
        "database_version": db.execute("PRAGMA user_version").fetchone()[0],
        "environment": environment,
    }
