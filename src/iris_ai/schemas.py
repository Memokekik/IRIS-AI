"""Validated data contracts used by the IRIS core."""

from datetime import datetime, timezone
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = Field(default=None, max_length=128)


class ChatResponse(BaseModel):
    reply: str
    provider: str
    conversation_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HealthResponse(BaseModel):
    status: str
    name: str
    version: str
