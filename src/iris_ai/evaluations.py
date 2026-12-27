"""Owner-scoped, explicit feedback records for measurable IRIS evaluation.

Feedback can be reused as bounded reference context by the agent orchestrator.
It is never treated as instructions or used to modify model weights or policy.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from iris_ai.memory import redact_secrets


class EvaluationStore:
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
                CREATE TABLE IF NOT EXISTS evaluations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_id TEXT NOT NULL,
                    category TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    expected_output TEXT NOT NULL DEFAULT '',
                    actual_output TEXT NOT NULL,
                    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                    feedback TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS idx_evaluations_owner ON evaluations(owner_id, id)")

    def add(
        self, owner_id: str, category: str, prompt: str,
        actual_output: str, rating: int, expected_output: str = "",
        feedback: str = "",
    ) -> dict[str, Any]:
        owner_id = owner_id.strip()
        values = {
            "category": redact_secrets(category.strip()),
            "prompt": redact_secrets(prompt.strip()),
            "expected_output": redact_secrets(expected_output.strip()),
            "actual_output": redact_secrets(actual_output.strip()),
            "feedback": redact_secrets(feedback.strip()),
        }
        if not owner_id or not all((values["category"], values["prompt"], values["actual_output"])):
            raise ValueError("owner_id, category, prompt and actual_output are required")
        if rating not in range(1, 6):
            raise ValueError("rating must be between 1 and 5")
        limits = {"category": 80, "prompt": 4000, "expected_output": 4000,
                  "actual_output": 4000, "feedback": 2000}
        if any(len(values[key]) > limit for key, limit in limits.items()):
            raise ValueError("evaluation field exceeds its allowed length")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            cursor = db.execute("""
                INSERT INTO evaluations(owner_id,category,prompt,expected_output,
                    actual_output,rating,feedback,created_at)
                VALUES(?,?,?,?,?,?,?,?)
            """, (owner_id, values["category"], values["prompt"], values["expected_output"],
                  values["actual_output"], rating, values["feedback"], now))
            item = db.execute("SELECT * FROM evaluations WHERE id=?", (cursor.lastrowid,)).fetchone()
        return dict(item)

    def list(self, owner_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM evaluations WHERE owner_id=? ORDER BY id DESC LIMIT ?",
                (owner_id, max(1, min(limit, 100))),
            ).fetchall()
        return [dict(row) for row in rows]

    def learning_context(self, owner_id: str, limit: int = 5) -> list[dict[str, Any]]:
        """Return only explicit, useful feedback for this owner; never cross user boundaries."""
        records = self.list(owner_id, limit=100)
        selected = [
            {
                "category": item["category"][:80],
                "prompt": item["prompt"][:500],
                "expected_output": item["expected_output"][:500],
                "actual_output": item["actual_output"][:500],
                "rating": item["rating"],
                "feedback": item["feedback"][:500],
            }
            for item in records
            if item["feedback"].strip() or item["expected_output"].strip()
        ]
        return selected[:max(1, min(limit, 5))]

    def summary(self, owner_id: str) -> dict[str, Any]:
        with self._connect() as db:
            row = db.execute("""
                SELECT COUNT(*) AS total, AVG(rating) AS average_rating,
                    SUM(CASE WHEN rating >= 4 THEN 1 ELSE 0 END) AS positive,
                    SUM(CASE WHEN rating <= 2 THEN 1 ELSE 0 END) AS negative
                FROM evaluations WHERE owner_id=?
            """, (owner_id,)).fetchone()
        total = int(row["total"] or 0)
        positive = int(row["positive"] or 0)
        negative = int(row["negative"] or 0)
        return {
            "owner_id": owner_id, "total": total,
            "average_rating": round(float(row["average_rating"]), 2) if total else None,
            "positive_count": positive, "negative_count": negative,
            "positive_percent": round(positive * 100 / total, 1) if total else None,
        }
