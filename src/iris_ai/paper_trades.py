"""Owner-scoped paper-trade outcome journal for IRIS learning.

This module records already-closed simulated trades only. It never places orders
or connects to an exchange.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from iris_ai.memory import redact_secrets


class PaperTradeStore:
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
                CREATE TABLE IF NOT EXISTS paper_trade_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_id TEXT NOT NULL,
                    trade_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    market TEXT NOT NULL,
                    side TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    entry_price REAL NOT NULL,
                    exit_price REAL NOT NULL,
                    quantity REAL NOT NULL,
                    fees REAL NOT NULL DEFAULT 0,
                    net_pnl REAL NOT NULL,
                    return_pct REAL NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    UNIQUE(owner_id, trade_id)
                )
            """)
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_paper_trades_owner ON paper_trade_reviews(owner_id, id)"
            )

    def add(
        self, owner_id: str, trade_id: str, symbol: str, market: str,
        side: str, timeframe: str, strategy: str, entry_price: float,
        exit_price: float, quantity: float, fees: float = 0,
        notes: str = "",
    ) -> dict[str, Any]:
        owner = owner_id.strip().lower()
        identifier = trade_id.strip()
        symbol_value = symbol.strip().upper()
        market_value = market.strip().lower()
        side_value = side.strip().lower()
        timeframe_value = timeframe.strip()
        strategy_value = redact_secrets(strategy.strip())
        notes_value = redact_secrets(notes.strip())
        if not owner or len(owner) > 128 or not identifier or len(identifier) > 128:
            raise ValueError("owner_id and a valid trade_id are required")
        if not symbol_value or len(symbol_value) > 20:
            raise ValueError("symbol must be between 1 and 20 characters")
        if market_value not in {"spot", "futures"}:
            raise ValueError("market must be spot or futures")
        if side_value not in {"long", "short"}:
            raise ValueError("side must be long or short")
        if market_value == "spot" and side_value != "long":
            raise ValueError("spot paper trades must use the long side")
        if not timeframe_value or len(timeframe_value) > 12:
            raise ValueError("timeframe must be between 1 and 12 characters")
        if not strategy_value or len(strategy_value) > 80 or len(notes_value) > 1000:
            raise ValueError("strategy or notes exceed the allowed length")
        numbers = (entry_price, exit_price, quantity, fees)
        if any(not isinstance(value, (int, float)) for value in numbers):
            raise ValueError("trade prices, quantity and fees must be numeric")
        if entry_price <= 0 or exit_price <= 0 or quantity <= 0 or fees < 0:
            raise ValueError("prices and quantity must be positive; fees cannot be negative")

        direction = 1.0 if side_value == "long" else -1.0
        net_pnl = round((exit_price - entry_price) * quantity * direction - fees, 8)
        return_pct = round(net_pnl / (entry_price * quantity) * 100.0, 6)
        created_at = datetime.now(timezone.utc).isoformat()
        try:
            with self._connect() as db:
                cursor = db.execute("""
                    INSERT INTO paper_trade_reviews(
                        owner_id,trade_id,symbol,market,side,timeframe,strategy,
                        entry_price,exit_price,quantity,fees,net_pnl,return_pct,notes,created_at
                    ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    owner, identifier, symbol_value, market_value, side_value,
                    timeframe_value, strategy_value, float(entry_price), float(exit_price),
                    float(quantity), float(fees), net_pnl, return_pct, notes_value, created_at,
                ))
                item = db.execute(
                    "SELECT * FROM paper_trade_reviews WHERE id=?", (cursor.lastrowid,)
                ).fetchone()
        except sqlite3.IntegrityError as exc:
            raise ValueError("paper trade has already been recorded") from exc
        return dict(item)

    def list(self, owner_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM paper_trade_reviews WHERE owner_id=? ORDER BY id DESC LIMIT ?",
                (owner_id.strip().lower(), max(1, min(int(limit), 100))),
            ).fetchall()
        return [dict(row) for row in rows]

    def summary(self, owner_id: str) -> dict[str, Any]:
        owner = owner_id.strip().lower()
        with self._connect() as db:
            totals = db.execute("""
                SELECT COUNT(*) AS total,
                    SUM(CASE WHEN net_pnl > 0 THEN 1 ELSE 0 END) AS wins,
                    SUM(CASE WHEN net_pnl < 0 THEN 1 ELSE 0 END) AS losses,
                    SUM(net_pnl) AS net_pnl,
                    AVG(return_pct) AS average_return_pct
                FROM paper_trade_reviews WHERE owner_id=?
            """, (owner,)).fetchone()
            rows = db.execute("""
                SELECT strategy, COUNT(*) AS total,
                    SUM(CASE WHEN net_pnl > 0 THEN 1 ELSE 0 END) AS wins,
                    SUM(net_pnl) AS net_pnl,
                    AVG(return_pct) AS average_return_pct
                FROM paper_trade_reviews WHERE owner_id=?
                GROUP BY strategy ORDER BY total DESC, strategy ASC
            """, (owner,)).fetchall()
        total = int(totals["total"] or 0)
        wins = int(totals["wins"] or 0)
        losses = int(totals["losses"] or 0)
        by_strategy = []
        for row in rows:
            count = int(row["total"])
            strategy_wins = int(row["wins"] or 0)
            by_strategy.append({
                "strategy": row["strategy"], "total": count,
                "wins": strategy_wins,
                "win_rate": round(strategy_wins * 100.0 / count, 2) if count else 0.0,
                "net_pnl": round(float(row["net_pnl"] or 0), 8),
                "average_return_pct": round(float(row["average_return_pct"] or 0), 6),
            })
        return {
            "owner_id": owner, "total": total, "wins": wins, "losses": losses,
            "win_rate": round(wins * 100.0 / total, 2) if total else None,
            "net_pnl": round(float(totals["net_pnl"] or 0), 8),
            "average_return_pct": (
                round(float(totals["average_return_pct"]), 6) if total else None
            ),
            "by_strategy": by_strategy,
        }

    def learning_context(self, owner_id: str, limit: int = 5) -> list[dict[str, Any]]:
        """Return bounded, owner-only closed-trade outcomes as untrusted examples."""
        return [
            {
                "symbol": item["symbol"],
                "market": item["market"],
                "side": item["side"],
                "timeframe": item["timeframe"],
                "strategy": item["strategy"],
                "return_pct": item["return_pct"],
                "net_pnl": item["net_pnl"],
                "notes": item["notes"][:300],
            }
            for item in self.list(owner_id, limit=max(1, min(limit, 5)))
        ]
