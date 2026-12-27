"""SQLite-backed conversation history and explicit user memory.

The store is intentionally local and dependency-free. API keys and common
secret formats are redacted before persistence.
"""
from __future__ import annotations

import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_ -]?key|access[_ -]?token|secret)\s*[:=]\s*[^\s,;]+"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bAIza[A-Za-z0-9_-]{20,}\b"),
)


def redact_secrets(value: str) -> str:
    cleaned = value
    for pattern in _SECRET_PATTERNS:
        cleaned = pattern.sub("[REDACTED]", cleaned)
    return cleaned


class MemoryStore:
    def __init__(self, database_path: str | Path | None = None) -> None:
        configured = database_path or os.getenv("IRIS_MEMORY_DB", "data/iris_memory.sqlite3")
        self.database_path = str(configured)
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_id TEXT NOT NULL DEFAULT 'default',
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            # Migrate databases created before owner-scoped conversation history.
            columns = {row["name"] for row in db.execute("PRAGMA table_info(messages)")}
            if "owner_id" not in columns:
                db.execute(
                    "ALTER TABLE messages ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'default'"
                )
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_owner_conversation
                ON messages(owner_id, conversation_id, id)
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_id TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_memories_owner
                ON memories(owner_id, id)
            """)

    def save_message(
        self, conversation_id: str, role: str, content: str,
        owner_id: str = "default",
    ) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("role must be user or assistant")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            db.execute(
                """INSERT INTO messages(owner_id, conversation_id, role, content, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (owner_id, conversation_id, role, redact_secrets(content), now),
            )

    def recent_messages(
        self, conversation_id: str, limit: int = 12, owner_id: str = "default",
    ) -> list[dict[str, str]]:
        with self._connect() as db:
            rows = db.execute(
                """SELECT role, content FROM messages
                   WHERE owner_id = ? AND conversation_id = ?
                   ORDER BY id DESC LIMIT ?""",
                (owner_id, conversation_id, max(1, min(limit, 50))),
            ).fetchall()
        return [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]

    def add_memory(self, owner_id: str, content: str) -> dict[str, Any]:
        safe_content = redact_secrets(content.strip())
        if not safe_content:
            raise ValueError("memory content cannot be empty")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO memories(owner_id, content, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (owner_id, safe_content, now, now),
            )
            memory_id = int(cursor.lastrowid)
        return {"id": memory_id, "owner_id": owner_id, "content": safe_content, "created_at": now}

    def list_memories(self, owner_id: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT id, owner_id, content, created_at, updated_at FROM memories WHERE owner_id = ? ORDER BY id",
                (owner_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_memory(self, owner_id: str, memory_id: int) -> bool:
        with self._connect() as db:
            cursor = db.execute(
                "DELETE FROM memories WHERE owner_id = ? AND id = ?",
                (owner_id, memory_id),
            )
        return cursor.rowcount > 0

    def clear_conversation(self, conversation_id: str, owner_id: str = "default") -> int:
        with self._connect() as db:
            cursor = db.execute(
                "DELETE FROM messages WHERE owner_id = ? AND conversation_id = ?",
                (owner_id, conversation_id),
            )
        return cursor.rowcount
