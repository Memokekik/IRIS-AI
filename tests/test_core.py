import pytest

from iris_ai.core import IrisCore
from iris_ai.providers.mock import MockProvider
from iris_ai.schemas import ChatRequest


@pytest.mark.asyncio
async def test_core_returns_mock_reply_and_conversation_id():
    core = IrisCore(MockProvider())
    result = await core.chat(ChatRequest(message="Merhaba IRIS"))

    assert result.provider == "mock"
    assert "Merhaba IRIS" in result.reply
    assert result.conversation_id


@pytest.mark.asyncio
async def test_core_preserves_conversation_id():
    core = IrisCore(MockProvider())
    result = await core.chat(
        ChatRequest(message="Devam", conversation_id="conversation-123")
    )

    assert result.conversation_id == "conversation-123"
