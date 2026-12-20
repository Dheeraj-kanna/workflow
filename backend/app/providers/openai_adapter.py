from collections.abc import AsyncGenerator

import openai
from openai import AsyncOpenAI

from app.providers.base import (
    BaseProviderAdapter,
    DiscoveredModel,
    GenerationRequest,
    GenerationResponse,
    ProviderError,
    StreamChunk,
)


class OpenAIAdapter(BaseProviderAdapter):
    provider_slug = "openai"

    async def validate_connection(self, api_key: str) -> tuple[bool, str | None]:
        try:
            client = AsyncOpenAI(api_key=api_key, timeout=15.0)
            await client.models.list()
            return True, None
        except Exception as exc:
            err = self.normalize_error(exc)
            return False, err.message

    async def discover_models(self, api_key: str) -> list[DiscoveredModel]:
        try:
            client = AsyncOpenAI(api_key=api_key, timeout=15.0)
            resp = await client.models.list()
            models: list[DiscoveredModel] = []
            for m in resp.data:
                if any(prefix in m.id for prefix in ("gpt-", "o1", "o3", "o4")):
                    models.append(
                        DiscoveredModel(
                            model_id=m.id,
                            display_name=m.id,
                            context_window=128000,
                            capabilities=["streaming", "coding", "tools", "json_mode"],
                        )
                    )
            return models
        except Exception as exc:
            raise self.normalize_error(exc) from exc

    def _build_messages(self, request: GenerationRequest) -> list[dict[str, str]]:
        msgs: list[dict[str, str]] = []
        if request.system_prompt:
            msgs.append({"role": "system", "content": request.system_prompt})
        for m in request.messages:
            msgs.append({"role": m.role, "content": m.content})
        return msgs

    async def generate(self, api_key: str, request: GenerationRequest) -> GenerationResponse:
        try:
            client = AsyncOpenAI(api_key=api_key, timeout=60.0)
            resp = await client.chat.completions.create(
                model=request.model_id,
                messages=self._build_messages(request),  # type: ignore[arg-type]
                temperature=request.temperature,
                max_tokens=request.max_tokens,
            )
            choice = resp.choices[0].message.content or ""
            usage = resp.usage
            return GenerationResponse(
                content=choice,
                provider_slug=self.provider_slug,
                model_id=request.model_id,
                input_tokens=usage.prompt_tokens if usage else 0,
                output_tokens=usage.completion_tokens if usage else 0,
                usage_source="provider_reported" if usage else "estimated",
            )
        except Exception as exc:
            raise self.normalize_error(exc) from exc

    async def stream(self, api_key: str, request: GenerationRequest) -> AsyncGenerator[StreamChunk, None]:
        try:
            client = AsyncOpenAI(api_key=api_key, timeout=60.0)
            stream = await client.chat.completions.create(
                model=request.model_id,
                messages=self._build_messages(request),  # type: ignore[arg-type]
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                stream=True,
                stream_options={"include_usage": True},
            )
            input_tokens = 0
            output_tokens = 0
            async for event in stream:
                if event.usage:
                    input_tokens = event.usage.prompt_tokens or 0
                    output_tokens = event.usage.completion_tokens or 0
                if event.choices:
                    delta = event.choices[0].delta.content or ""
                    if delta:
                        yield StreamChunk(delta_text=delta)
            yield StreamChunk(
                delta_text="",
                is_final=True,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                usage_source="provider_reported" if (input_tokens or output_tokens) else "estimated",
            )
        except Exception as exc:
            raise self.normalize_error(exc) from exc

    def normalize_error(self, exc: Exception) -> ProviderError:
        if isinstance(exc, ProviderError):
            return exc
        if isinstance(exc, openai.AuthenticationError):
            return ProviderError(
                "Invalid or revoked OpenAI API key.", self.provider_slug, "auth_error", 401, False
            )
        if isinstance(exc, openai.PermissionDeniedError):
            return ProviderError(
                "OpenAI API key lacks permission or project access.",
                self.provider_slug,
                "auth_error",
                403,
                False,
            )
        if isinstance(exc, openai.RateLimitError):
            msg = str(exc).lower()
            if "insufficient_quota" in msg or "exceeded your current quota" in msg or "billing" in msg:
                return ProviderError(
                    "OpenAI API quota exhausted or spending limit reached.",
                    self.provider_slug,
                    "quota_exhausted",
                    429,
                    True,
                )
            return ProviderError(
                "OpenAI rate limit reached. Please retry shortly.",
                self.provider_slug,
                "rate_limit",
                429,
                True,
            )
        if isinstance(exc, openai.NotFoundError):
            return ProviderError("Requested OpenAI model is unavailable.", self.provider_slug, "model_unavailable", 404, True)
        if isinstance(exc, (openai.APIConnectionError, openai.APITimeoutError)):
            return ProviderError("Network error connecting to OpenAI.", self.provider_slug, "network_error", 503, True)
        if isinstance(exc, openai.InternalServerError):
            return ProviderError("OpenAI service outage or internal error.", self.provider_slug, "outage", 500, True)
        if isinstance(exc, openai.BadRequestError):
            return ProviderError(f"OpenAI rejected request: {exc}", self.provider_slug, "invalid_request", 400, False)
        return ProviderError(f"OpenAI error: {exc}", self.provider_slug, "unknown", None, False)
