"""Validated request and response contracts for expertise modules."""
from pydantic import BaseModel, Field


class ExpertiseAskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class ExpertiseRouteRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class ExpertiseRouteResponse(BaseModel):
    module_id: str
    name: str
    description: str


class ExpertiseAskResponse(BaseModel):
    module_id: str
    module_name: str
    reply: str
    provider: str
