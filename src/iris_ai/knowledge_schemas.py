"""Request and response models for document knowledge retrieval."""
from pydantic import BaseModel, Field


class KnowledgeDocumentWrite(BaseModel):
    owner_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=100_000)


class KnowledgeDocument(BaseModel):
    id: int
    owner_id: str
    title: str
    created_at: str
    chunk_count: int


class KnowledgeSearchRequest(BaseModel):
    owner_id: str = Field(min_length=1, max_length=128)
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=5, ge=1, le=20)


class KnowledgeSearchResult(BaseModel):
    document_id: int
    title: str
    chunk_index: int
    content: str
    score: int
