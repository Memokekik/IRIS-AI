"""Validated data contracts used by the IRIS core."""

from datetime import datetime, timezone
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = Field(default=None, max_length=128)
    # Logical memory namespace. A future user-auth layer must derive this
    # server-side rather than trusting a client-supplied owner_id.
    owner_id: str = Field(default="default", min_length=1, max_length=128)


class ChatResponse(BaseModel):
    reply: str
    provider: str
    conversation_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MemoryWriteRequest(BaseModel):
    owner_id: str = Field(min_length=1, max_length=128)
    content: str = Field(min_length=1, max_length=2000)


class MemoryItem(BaseModel):
    id: int
    owner_id: str
    content: str
    created_at: str


class HealthResponse(BaseModel):
    status: str
    name: str
    version: str
