import os
import sqlite3
from contextlib import contextmanager
from typing import Generator

from app.config import DATABASE_PATH


def get_db_path() -> str:
    """Ensure the data directory exists and return the absolute DB path."""
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    return DATABASE_PATH


@contextmanager
def get_connection() -> Generator[sqlite3.Connection, None, None]:
    """
    Context manager that yields a sqlite3 connection with:
      - Row factory so columns are accessible by name (row["id"])
      - WAL mode for better concurrent read performance
      - Foreign key enforcement
      - Auto-commit on success, rollback on any exception
    """
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_tables() -> None:
    """
    Create the two core tables if they do not already exist.
    Safe to call multiple times (idempotent).
    """
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS feature_flags (
                id          INTEGER  PRIMARY KEY AUTOINCREMENT,
                name        TEXT     NOT NULL UNIQUE,
                enabled     INTEGER  NOT NULL DEFAULT 0,
                rule_type   TEXT     NOT NULL DEFAULT 'everyone'
                                     CHECK(rule_type IN ('everyone','group','percentage')),
                rule_value  TEXT,
                created_at  TEXT     NOT NULL DEFAULT (datetime('now')),
                updated_at  TEXT     NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS remote_configs (
                id          INTEGER  PRIMARY KEY AUTOINCREMENT,
                key         TEXT     NOT NULL UNIQUE,
                value       TEXT     NOT NULL,
                value_type  TEXT     NOT NULL DEFAULT 'string'
                                     CHECK(value_type IN ('string','number','boolean')),
                created_at  TEXT     NOT NULL DEFAULT (datetime('now')),
                updated_at  TEXT     NOT NULL DEFAULT (datetime('now'))
            );
        """)