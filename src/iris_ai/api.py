"""FastAPI entry point for the independent IRIS core."""

from fastapi import FastAPI, HTTPException

from iris_ai import __version__
from iris_ai.core import IrisCore
from iris_ai.providers.errors import ProviderError
from iris_ai.providers.factory import build_provider
from iris_ai.schemas import ChatRequest, ChatResponse, HealthResponse

app = FastAPI(title="IRIS-AI", version=__version__)
core = IrisCore(provider=build_provider())


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", name="IRIS-AI", version=__version__)


@app.post("/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    try:
        return await core.chat(request)
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
