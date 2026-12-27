import pytest

from iris_ai.providers.errors import ProviderError
from iris_ai.providers.fallback import FallbackProvider


class StubProvider:
    def __init__(self, name, result=None, error=None):
        self.name = name
        self.result = result
        self.error = error
        self.calls = 0

    async def generate(self, prompt):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


@pytest.mark.asyncio
async def test_fallback_uses_groq_after_gemini_503():
    primary = StubProvider("gemini", error=ProviderError("Gemini request failed (HTTP 503): busy"))
    fallback = StubProvider("groq", result="Groq yanıtı")
    provider = FallbackProvider(primary, fallback)

    assert await provider.generate("Merhaba") == "Groq yanıtı"
    assert primary.calls == 1
    assert fallback.calls == 1


@pytest.mark.asyncio
async def test_fallback_does_not_hide_permanent_gemini_errors():
    primary = StubProvider("gemini", error=ProviderError("Gemini request failed (HTTP 403): forbidden"))
    fallback = StubProvider("groq", result="Groq yanıtı")
    provider = FallbackProvider(primary, fallback)

    with pytest.raises(ProviderError, match="HTTP 403"):
        await provider.generate("Merhaba")
    assert fallback.calls == 0


@pytest.mark.asyncio
async def test_fallback_returns_primary_when_available():
    primary = StubProvider("gemini", result="Gemini yanıtı")
    fallback = StubProvider("groq", result="Groq yanıtı")
    provider = FallbackProvider(primary, fallback)

    assert await provider.generate("Merhaba") == "Gemini yanıtı"
    assert fallback.calls == 0
