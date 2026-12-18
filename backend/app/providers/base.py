from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from typing import Literal

ProviderErrorType = Literal[
    "auth_error",
    "rate_limit",
    "quota_exhausted",
    "outage",
    "network_error",
    "model_unavailable",
    "invalid_request",
    "unknown",
]


class ProviderError(Exception):
    """Normalized provider exception used by ModelRouter and FallbackManager."""

    def __init__(
        self,
        message: str,
        provider_slug: str,
        error_type: ProviderErrorType = "unknown",
        status_code: int | None = None,
        fallback_eligible: bool = False,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.provider_slug = provider_slug
        self.error_type = error_type
        self.status_code = status_code
        self.fallback_eligible = fallback_eligible


@dataclass
class NormalizedMessage:
    role: Literal["system", "user", "assistant"]
    content: str


@dataclass
class GenerationRequest:
    model_id: str
    messages: list[NormalizedMessage]
    system_prompt: str | None = None
    temperature: float = 0.7
    max_tokens: int = 4096


@dataclass
class GenerationResponse:
    content: str
    provider_slug: str
    model_id: str
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0
    usage_source: Literal["provider_reported", "estimated", "unavailable"] = "provider_reported"


@dataclass
class StreamChunk:
    delta_text: str = ""
    is_final: bool = False
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0
    usage_source: Literal["provider_reported", "estimated", "unavailable"] = "provider_reported"


@dataclass
class DiscoveredModel:
    model_id: str
    display_name: str
    context_window: int = 128000
    capabilities: list[str] = field(default_factory=lambda: ["streaming"])


class BaseProviderAdapter(ABC):
    """Universal interface implemented by every AI provider adapter."""

    provider_slug: str

    @abstractmethod
    async def validate_connection(self, api_key: str) -> tuple[bool, str | None]:
        """Validate that the API key works. Returns (is_valid, error_message)."""

    @abstractmethod
    async def discover_models(self, api_key: str) -> list[DiscoveredModel]:
        """Discover models available for the given API key."""

    @abstractmethod
    async def generate(self, api_key: str, request: GenerationRequest) -> GenerationResponse:
        """Generate a complete non-streaming response."""

    @abstractmethod
    def stream(self, api_key: str, request: GenerationRequest) -> AsyncGenerator[StreamChunk, None]:
        """Stream response chunks asynchronously."""

    @abstractmethod
    def normalize_error(self, exc: Exception) -> ProviderError:
        """Convert provider-specific exceptions into a normalized ProviderError."""
