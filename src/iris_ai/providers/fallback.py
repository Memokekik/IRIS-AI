"""Automatic provider fallback for transient upstream failures."""

from iris_ai.providers.errors import ProviderError


_TRANSIENT_MARKERS = (
    "HTTP 429",
    "HTTP 500",
    "HTTP 502",
    "HTTP 503",
    "HTTP 504",
    "TimeoutException",
    "ConnectTimeout",
    "ReadTimeout",
    "WriteTimeout",
    "ConnectError",
    "RemoteProtocolError",
)


class FallbackProvider:
    """Try the primary provider first; use fallback only for transient failures."""

    name = "auto(gemini/groq)"

    def __init__(self, primary, fallback) -> None:
        self.primary = primary
        self.fallback = fallback

    async def generate(self, prompt: str) -> str:
        try:
            return await self.primary.generate(prompt)
        except ProviderError as primary_error:
            message = str(primary_error)
            if not any(marker in message for marker in _TRANSIENT_MARKERS):
                raise
            try:
                return await self.fallback.generate(prompt)
            except ProviderError as fallback_error:
                raise ProviderError(
                    "Primary provider temporarily unavailable; "
                    f"fallback provider also failed: {fallback_error}"
                ) from fallback_error
