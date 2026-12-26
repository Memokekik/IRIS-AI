"""Application-independent conversation orchestration."""

from uuid import uuid4

from iris_ai.providers.base import ModelProvider
from iris_ai.schemas import ChatRequest, ChatResponse


class IrisCore:
    def __init__(self, provider: ModelProvider) -> None:
        self.provider = provider

    async def chat(self, request: ChatRequest) -> ChatResponse:
        conversation_id = request.conversation_id or str(uuid4())
        reply = await self.provider.generate(request.message)
        return ChatResponse(
            reply=reply,
            provider=self.provider.name,
            conversation_id=conversation_id,
        )
