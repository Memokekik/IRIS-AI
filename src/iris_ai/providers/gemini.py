"""Google Gemini REST API adapter."""

import httpx

from iris_ai.providers.errors import ProviderError


class GeminiProvider:
    name = "gemini"

    def __init__(self, *, api_key: str, model: str) -> None:
        if not api_key:
            raise ValueError("API key is required for provider: gemini")
        self.api_key = api_key
        self.model = model

    async def generate(self, prompt: str) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                response = await client.post(url, params={"key": self.api_key}, json=payload)
                response.raise_for_status()
                data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except httpx.HTTPStatusError as exc:
            # Google returns a useful, structured reason (invalid key, disabled API,
            # quota, unavailable model, etc.). Surface only the safe error message;
            # never include request URLs or query parameters because the API key is
            # passed as a query parameter.
            try:
                error = exc.response.json().get("error", {})
                reason = error.get("message") or error.get("status") or "Unknown upstream error"
            except (ValueError, TypeError, AttributeError):
                reason = "Google returned an HTTP error"
            reason = str(reason).replace(self.api_key, "[redacted]")[:300]
            raise ProviderError(
                f"Gemini request failed (HTTP {exc.response.status_code}): {reason}"
            ) from exc
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError(f"Gemini request failed: {type(exc).__name__}") from exc
