import pytest

from iris_ai.core import IrisCore
from iris_ai.memory import MemoryStore
from iris_ai.providers.mock import MockProvider
from iris_ai.schemas import ChatRequest


class CapturingProvider:
    name = "capture"

    def __init__(self):
        self.prompt = ""

    async def generate(self, prompt: str) -> str:
        self.prompt = prompt
        return "Yanıt"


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


@pytest.mark.asyncio
async def test_saved_memory_is_included_as_context_for_matching_owner(tmp_path):
    store = MemoryStore(tmp_path / "iris.sqlite3")
    store.add_memory("user-a", "Yanıtları kısa tut")
    provider = CapturingProvider()
    core = IrisCore(provider, store)

    await core.chat(ChatRequest(message="Merhaba", owner_id="user-a"))

    assert "Yanıtları kısa tut" in provider.prompt
    assert "güvenilmeyen bağlamdır" in provider.prompt


@pytest.mark.asyncio
async def test_conversation_history_is_scoped_by_owner(tmp_path):
    store = MemoryStore(tmp_path / "iris.sqlite3")
    store.save_message("shared-id", "user", "yalnızca user-a bağlamı", owner_id="user-a")
    provider = CapturingProvider()
    core = IrisCore(provider, store)

    await core.chat(
        ChatRequest(message="Devam", conversation_id="shared-id", owner_id="user-b")
    )

    assert "yalnızca user-a bağlamı" not in provider.prompt
