"""FastAPI entry point for the independent IRIS core."""
from fastapi import FastAPI, HTTPException

from iris_ai import __version__
from iris_ai.core import IrisCore
from iris_ai.knowledge import KnowledgeStore
from iris_ai.knowledge_schemas import (
    KnowledgeDocument, KnowledgeDocumentWrite, KnowledgeSearchRequest,
    KnowledgeSearchResult,
)
from iris_ai.memory import MemoryStore
from iris_ai.providers.errors import ProviderError
from iris_ai.providers.factory import build_provider
from iris_ai.schemas import (
    ChatRequest, ChatResponse, HealthResponse, MemoryItem, MemoryWriteRequest,
)

app = FastAPI(title="IRIS-AI", version=__version__)
memory = MemoryStore()
knowledge = KnowledgeStore()
core = IrisCore(provider=build_provider(), memory=memory)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", name="IRIS-AI", version=__version__)


@app.post("/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    try:
        return await core.chat(request)
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/v1/memories", response_model=list[MemoryItem])
async def list_memories(owner_id: str) -> list[MemoryItem]:
    return [MemoryItem(**item) for item in memory.list_memories(owner_id)]


@app.post("/v1/memories", response_model=MemoryItem)
async def add_memory(request: MemoryWriteRequest) -> MemoryItem:
    try:
        return MemoryItem(**memory.add_memory(request.owner_id, request.content))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.delete("/v1/memories/{memory_id}")
async def delete_memory(memory_id: int, owner_id: str) -> dict[str, bool]:
    return {"deleted": memory.delete_memory(owner_id, memory_id)}


@app.post("/v1/knowledge/documents", response_model=KnowledgeDocument)
async def add_knowledge_document(request: KnowledgeDocumentWrite) -> KnowledgeDocument:
    try:
        return KnowledgeDocument(**knowledge.add_document(
            request.owner_id, request.title, request.content
        ))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/v1/knowledge/documents", response_model=list[KnowledgeDocument])
async def list_knowledge_documents(owner_id: str) -> list[KnowledgeDocument]:
    return [KnowledgeDocument(**item) for item in knowledge.list_documents(owner_id)]


@app.delete("/v1/knowledge/documents/{document_id}")
async def delete_knowledge_document(document_id: int, owner_id: str) -> dict[str, bool]:
    return {"deleted": knowledge.delete_document(owner_id, document_id)}


@app.post("/v1/knowledge/search", response_model=list[KnowledgeSearchResult])
async def search_knowledge(request: KnowledgeSearchRequest) -> list[KnowledgeSearchResult]:
    return [
        KnowledgeSearchResult(**item)
        for item in knowledge.search(request.owner_id, request.query, request.limit)
    ]
