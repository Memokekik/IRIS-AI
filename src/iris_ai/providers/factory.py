"""Construct the configured provider without coupling it to the API layer."""

from iris_ai.config import setting, provider_name
from iris_ai.providers.errors import ProviderError
from iris_ai.providers.fallback import FallbackProvider
from iris_ai.providers.gemini import GeminiProvider
from iris_ai.providers.anthropic import AnthropicProvider
from iris_ai.providers.mock import MockProvider
from iris_ai.providers.openai_compatible import OpenAICompatibleProvider


def build_provider():
    name = provider_name()
    if name == "anthropic":
        primary = AnthropicProvider(
            api_key=setting("ANTHROPIC_API_KEY"),
            model=setting("ANTHROPIC_MODEL", "claude-opus-5-6"),
            effort=setting("ANTHROPIC_EFFORT", "medium"),
            max_tokens=int(setting("ANTHROPIC_MAX_TOKENS", "8192")),
        )
        gemini_key = setting("GEMINI_API_KEY")
        if not gemini_key or setting("IRIS_FALLBACK_ENABLED", "true").lower() in {"0", "false", "no"}:
            return primary
        fallback = GeminiProvider(
            api_key=gemini_key,
            model=setting("GEMINI_MODEL", "gemini-2.0-flash"),
        )
        return FallbackProvider(primary, fallback)
    if name == "mock":
        return MockProvider()
    if name == "gemini":
        primary = GeminiProvider(
            api_key=setting("GEMINI_API_KEY"),
            model=setting("GEMINI_MODEL", "gemini-2.0-flash"),
        )
        groq_key = setting("GROQ_API_KEY")
        if not groq_key or setting("IRIS_FALLBACK_ENABLED", "true").lower() in {"0", "false", "no"}:
            return primary
        fallback = OpenAICompatibleProvider(
            name="groq",
            api_key=groq_key,
            base_url=setting("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
            model=setting("GROQ_MODEL", "llama-3.3-70b-versatile"),
        )
        return FallbackProvider(primary, fallback)
    if name == "groq":
        return OpenAICompatibleProvider(
            name="groq",
            api_key=setting("GROQ_API_KEY"),
            base_url=setting("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
            model=setting("GROQ_MODEL", "llama-3.3-70b-versatile"),
        )
    if name == "openrouter":
        return OpenAICompatibleProvider(
            name="openrouter",
            api_key=setting("OPENROUTER_API_KEY"),
            base_url=setting("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
            model=setting("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
        )
    raise ValueError(f"Unsupported IRIS_PROVIDER: {name}")
