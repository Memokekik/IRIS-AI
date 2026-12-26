"""Provider abstraction; concrete vendors can be added without changing the core."""

from typing import Protocol


class ModelProvider(Protocol):
    name: str

    async def generate(self, prompt: str) -> str:
        """Generate a response for a plain-text prompt."""
        ...
