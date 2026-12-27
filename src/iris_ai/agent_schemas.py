"""Request and response models for multi-agent orchestration."""
from pydantic import BaseModel, Field


class AgentRunRequest(BaseModel):
    owner_id: str = Field(min_length=1, max_length=128)
    request: str = Field(min_length=1, max_length=4000)


class AgentResult(BaseModel):
    role: str
    content: str


class AgentRunResponse(BaseModel):
    owner_id: str
    status: str
    agents: list[AgentResult]
    summary: str
    learning_examples_used: int = 0
    paper_trade_examples_used: int = 0
    executed_actions: list[str]
