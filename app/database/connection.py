"""Database connection and transaction management (SQLite).

Provides a context manager for safe connections, row-as-dict mapping,
foreign-key enforcement, and automatic commit/rollback transactions.
"""

from collections.abc import Iterator
from contextlib import contextmanager
import sqlite3

from app.config import get_database_path


class DatabaseError(Exception):
    """Domain-safe database error raised when storage operations fail."""


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection wrapped in an automatic transaction.

    Commits on clean exit and rolls back on any exception.
    """
    db_path = get_database_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        yield conn
        conn.commit()
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Database operation failed: {exc}") from exc
    except Exception:
        if conn is not None:
            conn.rollback()
        raise
    finally:
        if conn is not None:
            conn.close()
