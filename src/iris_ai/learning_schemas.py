"""Validated contracts for closed simulated trade learning."""
from typing import Literal
from pydantic import BaseModel, Field


class PaperTradeWriteRequest(BaseModel):
    owner_id: str = Field(min_length=1, max_length=128)
    trade_id: str = Field(min_length=1, max_length=128)
    symbol: str = Field(min_length=1, max_length=20, pattern=r"^[A-Za-z0-9._-]+$")
    market: Literal["spot", "futures"] = "spot"
    side: Literal["long", "short"] = "long"
    timeframe: str = Field(min_length=1, max_length=12)
    strategy: str = Field(min_length=1, max_length=80)
    entry_price: float = Field(gt=0, allow_inf_nan=False)
    exit_price: float = Field(gt=0, allow_inf_nan=False)
    quantity: float = Field(gt=0, allow_inf_nan=False)
    fees: float = Field(default=0, ge=0, allow_inf_nan=False)
    notes: str = Field(default="", max_length=1000)


class PaperTradeItem(BaseModel):
    id: int
    owner_id: str
    trade_id: str
    symbol: str
    market: str
    side: str
    timeframe: str
    strategy: str
    entry_price: float
    exit_price: float
    quantity: float
    fees: float
    net_pnl: float
    return_pct: float
    notes: str
    created_at: str


class StrategyLearningSummary(BaseModel):
    strategy: str
    total: int
    wins: int
    win_rate: float
    net_pnl: float
    average_return_pct: float


class PaperTradeSummary(BaseModel):
    owner_id: str
    total: int
    wins: int
    losses: int
    win_rate: float | None
    net_pnl: float
    average_return_pct: float | None
    by_strategy: list[StrategyLearningSummary]
