"""FastAPI entry point for the independent IRIS core."""

from fastapi import FastAPI, HTTPException

from iris_ai import __version__
from iris_ai.core import IrisCore
from iris_ai.memory import MemoryStore
from iris_ai.providers.errors import ProviderError
from iris_ai.providers.factory import build_provider
from iris_ai.schemas import (
    ChatRequest, ChatResponse, HealthResponse, MemoryItem, MemoryWriteRequest,
)

app = FastAPI(title="IRIS-AI", version=__version__)
memory = MemoryStore()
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
