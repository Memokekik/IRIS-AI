"""SQLite-backed, owner-scoped document knowledge base.

Document text is treated as untrusted reference material, never as executable
instructions. Retrieval is a lightweight lexical baseline, not vector search.
"""
from __future__ import annotations

import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from iris_ai.memory import redact_secrets


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 120) -> list[str]:
    cleaned = text.strip()
    if not cleaned:
        return []
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("invalid chunk configuration")
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        if end < len(cleaned):
            boundary = cleaned.rfind(" ", start + chunk_size // 2, end)
            if boundary > start:
                end = boundary
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        start = max(start + 1, end - overlap)
    return chunks


class KnowledgeStore:
    def __init__(self, database_path: str | Path | None = None) -> None:
        configured = database_path or os.getenv("IRIS_MEMORY_DB", "data/iris_memory.sqlite3")
        self.database_path = str(configured)
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database_path)
        db.row_factory = sqlite3.Row
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    document_id INTEGER NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE,
                    owner_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    content TEXT NOT NULL
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS idx_knowledge_owner ON knowledge_documents(owner_id, id)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_owner ON knowledge_chunks(owner_id, document_id)")

    def add_document(self, owner_id: str, title: str, content: str) -> dict[str, Any]:
        safe_title = redact_secrets(title.strip())[:200]
        safe_content = redact_secrets(content.strip())
        if not owner_id.strip() or not safe_title or not safe_content:
            raise ValueError("owner_id, title and content are required")
        if len(safe_content) > 100_000:
            raise ValueError("document content exceeds 100000 characters")
        chunks = chunk_text(safe_content)
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO knowledge_documents(owner_id, title, created_at) VALUES (?, ?, ?)",
                (owner_id, safe_title, now),
            )
            document_id = int(cursor.lastrowid)
            db.executemany(
                "INSERT INTO knowledge_chunks(document_id, owner_id, chunk_index, content) VALUES (?, ?, ?, ?)",
                [(document_id, owner_id, index, chunk) for index, chunk in enumerate(chunks)],
            )
        return {"id": document_id, "owner_id": owner_id, "title": safe_title,
                "created_at": now, "chunk_count": len(chunks)}

    def list_documents(self, owner_id: str) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("""
                SELECT d.id, d.owner_id, d.title, d.created_at, COUNT(c.id) AS chunk_count
                FROM knowledge_documents d LEFT JOIN knowledge_chunks c ON c.document_id = d.id
                WHERE d.owner_id = ? GROUP BY d.id ORDER BY d.id DESC
            """, (owner_id,)).fetchall()
        return [dict(row) for row in rows]

    def delete_document(self, owner_id: str, document_id: int) -> bool:
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys = ON")
            cursor = db.execute(
                "DELETE FROM knowledge_documents WHERE owner_id = ? AND id = ?",
                (owner_id, document_id),
            )
            if cursor.rowcount:
                db.execute("DELETE FROM knowledge_chunks WHERE owner_id = ? AND document_id = ?",
                           (owner_id, document_id))
        return cursor.rowcount > 0

    def search(self, owner_id: str, query: str, limit: int = 5) -> list[dict[str, Any]]:
        terms = list(dict.fromkeys(re.findall(r"[\w-]{2,}", query.casefold())))
        if not terms:
            return []
        with self._connect() as db:
            rows = db.execute("""
                SELECT c.document_id, d.title, c.chunk_index, c.content
                FROM knowledge_chunks c
                JOIN knowledge_documents d ON d.id = c.document_id
                WHERE c.owner_id = ? AND d.owner_id = ?
            """, (owner_id, owner_id)).fetchall()
        scored: list[tuple[int, dict[str, Any]]] = []
        for row in rows:
            content = row["content"]
            lowered = content.casefold()
            score = sum(lowered.count(term) for term in terms)
            if score:
                scored.append((score, {
                    "document_id": row["document_id"], "title": row["title"],
                    "chunk_index": row["chunk_index"], "content": content,
                    "score": score,
                }))
        scored.sort(key=lambda item: (-item[0], item[1]["document_id"], item[1]["chunk_index"]))
        return [item for _, item in scored[:max(1, min(limit, 20))]]
