"""FastAPI entry point for the independent IRIS core."""

from fastapi import FastAPI

from iris_ai import __version__
from iris_ai.core import IrisCore
from iris_ai.providers.mock import MockProvider
from iris_ai.schemas import ChatRequest, ChatResponse, HealthResponse

app = FastAPI(title="IRIS-AI", version=__version__)
core = IrisCore(provider=MockProvider())


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", name="IRIS-AI", version=__version__)


@app.post("/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    return await core.chat(request)
