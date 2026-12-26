"""Adapter for OpenAI-compatible chat completion APIs (Groq/OpenRouter)."""

import httpx

from iris_ai.providers.errors import ProviderError


class OpenAICompatibleProvider:
    def __init__(self, *, name: str, api_key: str, base_url: str, model: str) -> None:
        if not api_key:
            raise ValueError(f"API key is required for provider: {name}")
        self.name = name
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def generate(self, prompt: str) -> str:
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {"model": self.model, "messages": [{"role": "user", "content": prompt}]}
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                response = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
            return data["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError(f"{self.name} request failed: {type(exc).__name__}") from exc
