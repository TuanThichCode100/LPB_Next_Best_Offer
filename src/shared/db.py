import sqlite3
from pathlib import Path

from shared.config import get_settings


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with Row factory and ensure parent directory exists."""
    target = Path(db_path) if db_path is not None else get_settings().db_path
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn
