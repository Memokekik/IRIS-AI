"""Persistent, owner-scoped planning and task tracking for IRIS.

Tasks are plans only. This module never executes external actions or trades.
"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STATUSES = {"planned", "in_progress", "completed", "cancelled"}
TRANSITIONS = {
    "planned": {"in_progress", "cancelled"},
    "in_progress": {"planned", "completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}
PRIORITIES = {"low", "normal", "high"}


class TaskStore:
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
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    steps_json TEXT NOT NULL DEFAULT '[]',
                    priority TEXT NOT NULL DEFAULT 'normal',
                    status TEXT NOT NULL DEFAULT 'planned',
                    due_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS idx_tasks_owner_status ON tasks(owner_id, status, id)")

    @staticmethod
    def _serialize(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item["steps"] = json.loads(item.pop("steps_json"))
        return item

    def create_task(
        self, owner_id: str, title: str, description: str = "",
        steps: list[str] | None = None, priority: str = "normal",
        due_at: str | None = None,
    ) -> dict[str, Any]:
        owner_id, title = owner_id.strip(), title.strip()
        description = description.strip()
        steps = [step.strip() for step in (steps or []) if step.strip()]
        if not owner_id or not title:
            raise ValueError("owner_id and title are required")
        if priority not in PRIORITIES:
            raise ValueError("priority must be low, normal or high")
        if len(title) > 200 or len(description) > 5000 or len(steps) > 50:
            raise ValueError("task content exceeds allowed limits")
        if any(len(step) > 500 for step in steps):
            raise ValueError("each step must be 500 characters or fewer")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            cursor = db.execute("""
                INSERT INTO tasks(owner_id,title,description,steps_json,priority,status,due_at,created_at,updated_at)
                VALUES(?,?,?,?,?,'planned',?,?,?)
            """, (owner_id, title, description, json.dumps(steps, ensure_ascii=False),
                  priority, due_at, now, now))
            row = db.execute("SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return self._serialize(row)

    def list_tasks(self, owner_id: str, status: str | None = None) -> list[dict[str, Any]]:
        if status is not None and status not in STATUSES:
            raise ValueError("invalid task status")
        with self._connect() as db:
            if status:
                rows = db.execute(
                    "SELECT * FROM tasks WHERE owner_id=? AND status=? ORDER BY id DESC",
                    (owner_id, status),
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT * FROM tasks WHERE owner_id=? ORDER BY id DESC", (owner_id,)
                ).fetchall()
        return [self._serialize(row) for row in rows]

    def get_task(self, owner_id: str, task_id: int) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM tasks WHERE owner_id=? AND id=?", (owner_id, task_id)
            ).fetchone()
        return self._serialize(row) if row else None

    def update_status(self, owner_id: str, task_id: int, new_status: str) -> dict[str, Any] | None:
        if new_status not in STATUSES:
            raise ValueError("invalid task status")
        with self._connect() as db:
            row = db.execute(
                "SELECT status FROM tasks WHERE owner_id=? AND id=?", (owner_id, task_id)
            ).fetchone()
            if row is None:
                return None
            current = row["status"]
            if new_status == current:
                return self.get_task(owner_id, task_id)
            if new_status not in TRANSITIONS[current]:
                raise ValueError(f"cannot change task status from {current} to {new_status}")
            now = datetime.now(timezone.utc).isoformat()
            db.execute(
                "UPDATE tasks SET status=?, updated_at=? WHERE owner_id=? AND id=?",
                (new_status, now, owner_id, task_id),
            )
        return self.get_task(owner_id, task_id)

    def delete_task(self, owner_id: str, task_id: int) -> bool:
        with self._connect() as db:
            cursor = db.execute("DELETE FROM tasks WHERE owner_id=? AND id=?", (owner_id, task_id))
        return cursor.rowcount > 0
