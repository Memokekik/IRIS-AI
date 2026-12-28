import httpx
import pytest

from iris_ai.providers.gemini import GeminiProvider
from iris_ai.providers.anthropic import AnthropicProvider
from iris_ai.providers.openai_compatible import OpenAICompatibleProvider


class FakeAsyncClient:
    def __init__(self, handler, **kwargs):
        self.handler = handler

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return None

    async def post(self, url, **kwargs):
        request = httpx.Request("POST", url, params=kwargs.get("params"), headers=kwargs.get("headers"), json=kwargs.get("json"))
        response = await self.handler(request)
        response.request = request
        return response


@pytest.mark.asyncio
async def test_openai_compatible_provider_parses_response(monkeypatch):
    async def handler(request):
        assert request.url.path.endswith("/chat/completions")
        return httpx.Response(200, json={"choices": [{"message": {"content": "Merhaba"}}]})

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: FakeAsyncClient(handler, **kwargs))
    provider = OpenAICompatibleProvider(name="test", api_key="secret", base_url="https://example.test/v1", model="test-model")
    assert await provider.generate("Selam") == "Merhaba"


@pytest.mark.asyncio
async def test_gemini_provider_parses_response(monkeypatch):
    async def handler(request):
        assert request.url.params["key"] == "secret"
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "Hazırım"}]}}]})

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: FakeAsyncClient(handler, **kwargs))
    provider = GeminiProvider(api_key="secret", model="test-model")
    assert await provider.generate("Selam") == "Hazırım"


def test_provider_requires_api_key():
    with pytest.raises(ValueError):
        GeminiProvider(api_key="", model="test-model")


@pytest.mark.asyncio
async def test_anthropic_opus_provider_parses_text_and_ignores_thinking(monkeypatch):
    async def handler(request):
        assert request.url.path == "/v1/messages"
        assert request.headers["x-api-key"] == "secret"
        assert request.headers["anthropic-version"] == "2026-10-21"
        return httpx.Response(200, json={"content": [
            {"type": "thinking", "thinking": "private reasoning"},
            {"type": "text", "text": "IRIS hazır."},
        ]})

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: FakeAsyncClient(handler, **kwargs))
    provider = AnthropicProvider(api_key="secret")
    assert await provider.generate("Selam") == "IRIS hazır."


def test_anthropic_provider_requires_key_and_valid_effort():
    with pytest.raises(ValueError):
        AnthropicProvider(api_key="")
    with pytest.raises(ValueError):
        AnthropicProvider(api_key="secret", effort="disabled")
