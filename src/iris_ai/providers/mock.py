"""A no-key provider for development and automated tests."""


class MockProvider:
    name = "mock"

    async def generate(self, prompt: str) -> str:
        cleaned = " ".join(prompt.split())
        return (
            "IRIS hazır. Şu anda güvenli test sağlayıcısı kullanılıyor. "
            f"Mesajını aldım: {cleaned}"
        )
