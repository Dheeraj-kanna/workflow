from collections.abc import AsyncGenerator

import anthropic
from anthropic import AsyncAnthropic

from app.providers.base import (
    BaseProviderAdapter,
    DiscoveredModel,
    GenerationRequest,
    GenerationResponse,
    ProviderError,
    StreamChunk,
)


class AnthropicAdapter(BaseProviderAdapter):
    provider_slug = "anthropic"

    async def validate_connection(self, api_key: str) -> tuple[bool, str | None]:
        try:
            client = AsyncAnthropic(api_key=api_key, timeout=15.0)
            await client.models.list(limit=5)
            return True, None
        except Exception as exc:
            err = self.normalize_error(exc)
            return False, err.message

    async def discover_models(self, api_key: str) -> list[DiscoveredModel]:
        try:
            client = AsyncAnthropic(api_key=api_key, timeout=15.0)
            resp = await client.models.list(limit=20)
            return [
                DiscoveredModel(
                    model_id=m.id,
                    display_name=getattr(m, "display_name", m.id) or m.id,
                    context_window=200000,
                    capabilities=["streaming", "coding", "vision", "reasoning", "tools"],
                )
                for m in resp.data
            ]
        except Exception as exc:
            raise self.normalize_error(exc) from exc

    def _build_messages(self, request: GenerationRequest) -> list[dict[str, str]]:
        msgs: list[dict[str, str]] = []
        for m in request.messages:
            if m.role in ("user", "assistant"):
                msgs.append({"role": m.role, "content": m.content})
        return msgs

    async def generate(self, api_key: str, request: GenerationRequest) -> GenerationResponse:
        try:
            client = AsyncAnthropic(api_key=api_key, timeout=60.0)
            kwargs: dict = {
                "model": request.model_id,
                "messages": self._build_messages(request),
                "max_tokens": request.max_tokens,
                "temperature": request.temperature,
            }
            if request.system_prompt:
                kwargs["system"] = request.system_prompt
            resp = await client.messages.create(**kwargs)
            text = "".join(
                block.text for block in resp.content if getattr(block, "type", None) == "text"
            )
            return GenerationResponse(
                content=text,
                provider_slug=self.provider_slug,
                model_id=request.model_id,
                input_tokens=resp.usage.input_tokens if resp.usage else 0,
                output_tokens=resp.usage.output_tokens if resp.usage else 0,
                usage_source="provider_reported" if resp.usage else "estimated",
            )
        except Exception as exc:
            raise self.normalize_error(exc) from exc

    async def stream(self, api_key: str, request: GenerationRequest) -> AsyncGenerator[StreamChunk, None]:
        try:
            client = AsyncAnthropic(api_key=api_key, timeout=60.0)
            kwargs: dict = {
                "model": request.model_id,
                "messages": self._build_messages(request),
                "max_tokens": request.max_tokens,
                "temperature": request.temperature,
            }
            if request.system_prompt:
                kwargs["system"] = request.system_prompt
            async with client.messages.stream(**kwargs) as stream:
                async for text in stream.text_stream:
                    yield StreamChunk(delta_text=text)
                final = await stream.get_final_message()
                yield StreamChunk(
                    delta_text="",
                    is_final=True,
                    input_tokens=final.usage.input_tokens if final.usage else 0,
                    output_tokens=final.usage.output_tokens if final.usage else 0,
                    usage_source="provider_reported" if final.usage else "estimated",
                )
        except Exception as exc:
            raise self.normalize_error(exc) from exc

    def normalize_error(self, exc: Exception) -> ProviderError:
        if isinstance(exc, ProviderError):
            return exc
        if isinstance(exc, anthropic.AuthenticationError):
            return ProviderError("Invalid Anthropic API key.", self.provider_slug, "auth_error", 401, False)
        if isinstance(exc, anthropic.RateLimitError):
            return ProviderError("Anthropic rate limit or quota reached.", self.provider_slug, "rate_limit", 429, True)
        if isinstance(exc, anthropic.NotFoundError):
            return ProviderError("Requested Claude model is unavailable.", self.provider_slug, "model_unavailable", 404, True)
        if isinstance(exc, (anthropic.APIConnectionError, anthropic.APITimeoutError)):
            return ProviderError("Network error connecting to Anthropic.", self.provider_slug, "network_error", 503, True)
        if isinstance(exc, anthropic.InternalServerError):
            return ProviderError("Anthropic service outage or internal error.", self.provider_slug, "outage", 500, True)
        if isinstance(exc, anthropic.BadRequestError):
            return ProviderError(f"Anthropic rejected request: {exc}", self.provider_slug, "invalid_request", 400, False)
        return ProviderError(f"Anthropic error: {exc}", self.provider_slug, "unknown", None, False)
