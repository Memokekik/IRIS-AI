"""Small SQLite/PostgreSQL compatibility layer for IRIS stores.

Set IRIS_DATABASE_URL to a PostgreSQL URL (Neon supports postgres:// and
postgresql://). Without it, the existing SQLite backend remains unchanged.
"""
from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path
from typing import Any

_INSERT_TABLE = re.compile(r"^\s*INSERT\s+INTO\s+([a-zA-Z_][a-zA-Z0-9_]*)", re.I)


def database_url() -> str:
    return os.getenv("IRIS_DATABASE_URL", "").strip()


def is_postgres() -> bool:
    return bool(database_url())


def is_integrity_error(exc: BaseException) -> bool:
    if isinstance(exc, sqlite3.IntegrityError):
        return True
    try:
        import psycopg
        return isinstance(exc, psycopg.IntegrityError)
    except ImportError:
        return False


class _PgCursor:
    def __init__(self, cursor: Any) -> None:
        self._cursor = cursor
        self.lastrowid = None

    def execute(self, sql: str, params: Any = None):
        statement = sql.strip()
        if statement.upper().startswith("PRAGMA "):
            self._cursor = self._cursor.execute("SELECT 1")
            return self
        statement = statement.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "BIGSERIAL PRIMARY KEY")
        statement = re.sub(r"\bBLOB\b", "BYTEA", statement, flags=re.I)
        statement = statement.replace("?", "%s")
        match = _INSERT_TABLE.match(statement)
        if match and match.group(1).lower() != "auth_users" and "RETURNING" not in statement.upper():
            statement += " RETURNING id"
            self._cursor = self._cursor.execute(statement, params or ())
            row = self._cursor.fetchone()
            self.lastrowid = row["id"] if row else None
        else:
            self._cursor = self._cursor.execute(statement, params or ())
        return self

    def executemany(self, sql: str, seq: Any):
        statement = sql.strip().replace("?", "%s")
        self._cursor = self._cursor.executemany(statement, seq)
        return self

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    @property
    def rowcount(self):
        return self._cursor.rowcount


class _PgConnection:
    def __init__(self, connection: Any) -> None:
        self._connection = connection

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self._connection.commit()
            else:
                self._connection.rollback()
        finally:
            self._connection.close()
        return False

    def execute(self, sql: str, params: Any = None):
        return _PgCursor(self._connection.cursor()).execute(sql, params)

    def executemany(self, sql: str, seq: Any):
        return _PgCursor(self._connection.cursor()).executemany(sql, seq)


def connect_database(database_path: str | Path):
    url = database_url()
    if not url:
        connection = sqlite3.connect(str(database_path))
        connection.row_factory = sqlite3.Row
        return connection
    try:
        import psycopg
        from psycopg.rows import dict_row
    except ImportError as exc:
        raise RuntimeError("PostgreSQL is configured but psycopg[binary] is not installed") from exc
    normalized = url
    if normalized.startswith("postgres://"):
        normalized = "postgresql://" + normalized[len("postgres://"):]
    return _PgConnection(psycopg.connect(normalized, row_factory=dict_row))


def prepare_database_path(database_path: str | Path) -> None:
    if not is_postgres() and str(database_path) != ":memory:":
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)
