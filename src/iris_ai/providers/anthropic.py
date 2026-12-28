"""Anthropic Messages API adapter for Claude Opus 5.6."""

import httpx

from iris_ai.providers.errors import ProviderError


class AnthropicProvider:
    """Claude Opus 5.6 with adaptive thinking and bounded response size."""

    name = "anthropic"

    def __init__(self, *, api_key: str, model: str = "claude-opus-5-6",
                 effort: str = "medium", max_tokens: int = 8192) -> None:
        if not api_key:
            raise ValueError("API key is required for provider: anthropic")
        if effort not in {"low", "medium", "high", "xhigh", "max"}:
            raise ValueError("Unsupported Anthropic effort level")
        if not 256 <= max_tokens <= 32768:
            raise ValueError("max_tokens must be between 256 and 32768")
        self.api_key = api_key
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens

    async def generate(self, prompt: str) -> str:
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2026-10-21",
            "content-type": "application/json",
            "accept": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "output_config": {"effort": self.effort},
            "messages": [{"role": "user", "content": prompt}],
        }
        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                response = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()

            # Opus 5.6 can return thinking blocks before text blocks.
            # Only user-facing text is forwarded; internal thinking is never exposed.
            blocks = data.get("content", [])
            result = "\n".join(
                str(block.get("text", "")).strip()
                for block in blocks
                if isinstance(block, dict) and block.get("type") == "text"
                and str(block.get("text", "")).strip()
            ).strip()
            if not result:
                raise ProviderError("Anthropic returned no text content")
            return result
        except httpx.HTTPStatusError as exc:
            try:
                body = exc.response.json()
                detail = body.get("error", {}).get("message") or body.get("message") or "Unknown upstream error"
            except (ValueError, TypeError, AttributeError):
                detail = "Anthropic returned an HTTP error"
            detail = str(detail).replace(self.api_key, "[redacted]")[:300]
            raise ProviderError(
                f"Anthropic request failed (HTTP {exc.response.status_code}): {detail}"
            ) from exc
        except ProviderError:
            raise
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError(f"Anthropic request failed: {type(exc).__name__}") from exc
