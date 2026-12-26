"""Pydantic models for IRIS planning and task tracking."""
from typing import Literal
from pydantic import BaseModel, Field

TaskStatus = Literal["planned", "in_progress", "completed", "cancelled"]
TaskPriority = Literal["low", "normal", "high"]


class TaskCreateRequest(BaseModel):
    owner_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    steps: list[str] = Field(default_factory=list, max_length=50)
    priority: TaskPriority = "normal"
    due_at: str | None = Field(default=None, max_length=64)


class TaskStatusUpdate(BaseModel):
    owner_id: str = Field(min_length=1, max_length=128)
    status: TaskStatus


class TaskResponse(BaseModel):
    id: int
    owner_id: str
    title: str
    description: str
    steps: list[str]
    priority: TaskPriority
    status: TaskStatus
    due_at: str | None
    created_at: str
    updated_at: str
