"""Validated contracts for explicit feedback and evaluation summaries."""
from pydantic import BaseModel, Field


class EvaluationWriteRequest(BaseModel):
    owner_id: str = Field(min_length=1, max_length=128)
    category: str = Field(min_length=1, max_length=80)
    prompt: str = Field(min_length=1, max_length=4000)
    actual_output: str = Field(min_length=1, max_length=4000)
    rating: int = Field(ge=1, le=5)
    expected_output: str = Field(default="", max_length=4000)
    feedback: str = Field(default="", max_length=2000)


class EvaluationItem(BaseModel):
    id: int
    owner_id: str
    category: str
    prompt: str
    expected_output: str
    actual_output: str
    rating: int
    feedback: str
    created_at: str


class EvaluationSummary(BaseModel):
    owner_id: str
    total: int
    average_rating: float | None
    positive_count: int
    negative_count: int
    positive_percent: float | None
