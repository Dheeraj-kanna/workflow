from app.providers.anthropic_adapter import AnthropicAdapter
from app.providers.base import BaseProviderAdapter
from app.providers.gemini_adapter import GeminiAdapter
from app.providers.openai_adapter import OpenAIAdapter


class ProviderRegistry:
    """Registry mapping provider slugs to their universal adapter implementations."""

    def __init__(self) -> None:
        self._adapters: dict[str, BaseProviderAdapter] = {
            "openai": OpenAIAdapter(),
            "gemini": GeminiAdapter(),
            "anthropic": AnthropicAdapter(),
        }

    def get(self, provider_slug: str) -> BaseProviderAdapter:
        adapter = self._adapters.get(provider_slug)
        if not adapter:
            raise ValueError(f"Unsupported provider: {provider_slug}")
        return adapter

    def register(self, provider_slug: str, adapter: BaseProviderAdapter) -> None:
        self._adapters[provider_slug] = adapter

    def supported_slugs(self) -> list[str]:
        return list(self._adapters.keys())


provider_registry = ProviderRegistry()
