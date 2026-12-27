"""FastAPI entry point for the independent IRIS core."""
from fastapi import FastAPI, HTTPException
from iris_ai.agents import AgentOrchestrator
from iris_ai.agent_schemas import AgentRunRequest, AgentRunResponse

from iris_ai import __version__
from iris_ai.core import IrisCore
from iris_ai.knowledge import KnowledgeStore
from iris_ai.knowledge_schemas import (
    KnowledgeDocument, KnowledgeDocumentWrite, KnowledgeSearchRequest,
    KnowledgeSearchResult,
)
from iris_ai.memory import MemoryStore
from iris_ai.evaluations import EvaluationStore
from iris_ai.evaluation_schemas import EvaluationItem, EvaluationSummary, EvaluationWriteRequest
from iris_ai.tasks import TaskStore
from iris_ai.voice import detect_wake_word, clean_voice_command
from iris_ai.voice_schemas import (WakeWordRequest, WakeWordResponse, VoiceCommandRequest, VoiceCommandResponse)
from iris_ai.task_schemas import TaskCreateRequest, TaskResponse, TaskStatusUpdate
from iris_ai.providers.errors import ProviderError
from iris_ai.providers.factory import build_provider
from iris_ai.schemas import (
    ChatRequest, ChatResponse, HealthResponse, MemoryItem, MemoryWriteRequest,
)

app = FastAPI(title="IRIS-AI", version=__version__)
memory = MemoryStore()
knowledge = KnowledgeStore()
tasks = TaskStore()
evaluations = EvaluationStore()
core = IrisCore(provider=build_provider(), memory=memory)
agents = AgentOrchestrator(core.provider.generate)


@app.post("/v1/agents/run", response_model=AgentRunResponse)
async def run_agents(request: AgentRunRequest) -> AgentRunResponse:
    try:
        result = await agents.run(request.owner_id, request.request)
        return AgentRunResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (RuntimeError, ProviderError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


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


@app.post("/v1/tasks", response_model=TaskResponse)
async def create_task(request: TaskCreateRequest) -> TaskResponse:
    try:
        return TaskResponse(**tasks.create_task(
            request.owner_id, request.title, request.description,
            request.steps, request.priority, request.due_at,
        ))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/v1/tasks", response_model=list[TaskResponse])
async def list_tasks(owner_id: str, status: str | None = None) -> list[TaskResponse]:
    try:
        return [TaskResponse(**item) for item in tasks.list_tasks(owner_id, status)]
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/v1/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int, owner_id: str) -> TaskResponse:
    item = tasks.get_task(owner_id, task_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskResponse(**item)


@app.patch("/v1/tasks/{task_id}/status", response_model=TaskResponse)
async def update_task_status(task_id: int, request: TaskStatusUpdate) -> TaskResponse:
    try:
        item = tasks.update_status(request.owner_id, task_id, request.status)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if item is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskResponse(**item)


@app.delete("/v1/tasks/{task_id}")
async def delete_task(task_id: int, owner_id: str) -> dict[str, bool]:
    return {"deleted": tasks.delete_task(owner_id, task_id)}


@app.post("/v1/evaluations", response_model=EvaluationItem)
async def add_evaluation(request: EvaluationWriteRequest) -> EvaluationItem:
    try:
        return EvaluationItem(**evaluations.add(
            request.owner_id, request.category, request.prompt,
            request.actual_output, request.rating, request.expected_output,
            request.feedback,
        ))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/v1/evaluations", response_model=list[EvaluationItem])
async def list_evaluations(owner_id: str, limit: int = 50) -> list[EvaluationItem]:
    return [EvaluationItem(**item) for item in evaluations.list(owner_id, limit)]


@app.get("/v1/evaluations/summary", response_model=EvaluationSummary)
async def evaluation_summary(owner_id: str) -> EvaluationSummary:
    return EvaluationSummary(**evaluations.summary(owner_id))


@app.post("/v1/voice/wake", response_model=WakeWordResponse)
async def voice_wake(request: WakeWordRequest) -> WakeWordResponse:
    result = detect_wake_word(request.transcript)
    return WakeWordResponse(detected=result.detected, command=result.command)


@app.post("/v1/voice/command", response_model=VoiceCommandResponse)
async def voice_command(request: VoiceCommandRequest) -> VoiceCommandResponse:
    message = clean_voice_command(request.transcript)
    if not message:
        raise HTTPException(status_code=422, detail="No command was recognized after the wake word")
    try:
        response = await core.chat(ChatRequest(
            message=message, conversation_id=request.conversation_id
        ))
        return VoiceCommandResponse(
            reply=response.reply,
            conversation_id=response.conversation_id,
            provider=response.provider,
        )
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
