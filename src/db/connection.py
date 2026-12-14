"""SQLite connection handling.

Every connection enables foreign-key enforcement (PRAGMA foreign_keys = ON)
and returns rows as sqlite3.Row. The db_session context manager commits on
success and rolls back automatically if an exception occurs.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")
DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "clinic.db"


def get_connection(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys enforced.

    Pass ":memory:" for an isolated in-memory database (used by tests).
    """
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create the tables and indexes from schema.sql if they do not exist."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    conn.commit()


@contextmanager
def db_session(db_path: str | Path = DEFAULT_DB_PATH):
    """Yield a connection; commit on success, roll back on any exception."""
    conn = get_connection(db_path)
    try:
        init_db(conn)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
