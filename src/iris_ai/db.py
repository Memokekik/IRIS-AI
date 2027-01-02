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
    return _PgConnection(psycopg.connect(normalized, row_factory=dict_row, prepare_threshold=None))


def prepare_database_path(database_path: str | Path) -> None:
    if not is_postgres() and str(database_path) != ":memory:":
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)


def migrate_sqlite_file_to_postgres(source_path: str | Path | None = None) -> dict[str, int]:
    """Copy legacy IRIS tables once; source SQLite file is never modified or deleted."""
    url = database_url()
    if not url:
        return {}
    source = Path(source_path or os.getenv("IRIS_SQLITE_MIGRATION_PATH", "data/iris_memory.sqlite3"))
    if not source.is_file():
        return {}
    tables = (
        "auth_users", "messages", "memories", "knowledge_documents",
        "knowledge_chunks", "tasks", "evaluations", "paper_trade_reviews",
    )
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError("PostgreSQL migration requires psycopg[binary]") from exc

    counts: dict[str, int] = {}
    with sqlite3.connect(str(source)) as old_db:
        old_db.row_factory = sqlite3.Row
        available = {
            row["name"] for row in old_db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        with psycopg.connect(url.replace("postgres://", "postgresql://", 1), prepare_threshold=None) as new_db:
            new_db.execute("""
                CREATE TABLE IF NOT EXISTS iris_sqlite_migrations (
                    source_name TEXT PRIMARY KEY,
                    migrated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
            marker = str(source.resolve())
            if new_db.execute(
                "SELECT 1 FROM iris_sqlite_migrations WHERE source_name=%s", (marker,)
            ).fetchone():
                return {}
            for table in tables:
                if table not in available:
                    continue
                columns = [row["name"] for row in old_db.execute(
                    f'PRAGMA table_info("{table}")'
                ).fetchall()]
                if not columns:
                    continue
                rows = old_db.execute(f'SELECT * FROM "{table}"').fetchall()
                if not rows:
                    counts[table] = 0
                    continue
                col_sql = ", ".join(f'"{name}"' for name in columns)
                placeholders = ", ".join(["%s"] * len(columns))
                statement = (
                    f'INSERT INTO "{table}" ({col_sql}) VALUES ({placeholders}) '
                    "ON CONFLICT DO NOTHING"
                )
                new_db.executemany(statement, [tuple(row[name] for name in columns) for row in rows])
                counts[table] = len(rows)
                if "id" in columns:
                    max_id = max((int(row["id"]) for row in rows), default=0)
                    new_db.execute(
                        "SELECT setval(pg_get_serial_sequence(%s, 'id'), %s, %s)",
                        (table, max(max_id, 1), max_id > 0),
                    )
            new_db.execute(
                "INSERT INTO iris_sqlite_migrations(source_name) VALUES (%s) ON CONFLICT DO NOTHING",
                (marker,),
            )
    return counts
