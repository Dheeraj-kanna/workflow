from collections.abc import AsyncGenerator

from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from app.providers.base import (
    BaseProviderAdapter,
    DiscoveredModel,
    GenerationRequest,
    GenerationResponse,
    ProviderError,
    StreamChunk,
)


class GeminiAdapter(BaseProviderAdapter):
    provider_slug = "gemini"

    async def validate_connection(self, api_key: str) -> tuple[bool, str | None]:
        try:
            client = genai.Client(api_key=api_key)
            # List a single page of models to verify key validity
            pager = await client.aio.models.list(config={"page_size": 5})
            _ = [m async for m in pager]
            return True, None
        except Exception as exc:
            err = self.normalize_error(exc)
            return False, err.message

    async def discover_models(self, api_key: str) -> list[DiscoveredModel]:
        try:
            client = genai.Client(api_key=api_key)
            pager = await client.aio.models.list(config={"page_size": 50})
            models: list[DiscoveredModel] = []
            async for m in pager:
                name = (m.name or "").removeprefix("models/")
                actions = getattr(m, "supported_actions", None)
                supports_generate = (
                    True if not actions else ("generateContent" in actions)
                )
                if (
                    "gemini" in name
                    and supports_generate
                    and not any(x in name for x in ("embedding", "aqa", "imagen", "veo", "-tts"))
                ):
                    models.append(
                        DiscoveredModel(
                            model_id=name,
                            display_name=m.display_name or name,
                            context_window=getattr(m, "input_token_limit", None) or 1000000,
                            capabilities=["streaming", "coding", "vision", "reasoning"],
                        )
                    )
            return models
        except Exception as exc:
            raise self.normalize_error(exc) from exc

    def _build_contents(self, request: GenerationRequest) -> list[genai_types.Content]:
        contents: list[genai_types.Content] = []
        for m in request.messages:
            role = "model" if m.role == "assistant" else "user"
            contents.append(
                genai_types.Content(
                    role=role,
                    parts=[genai_types.Part.from_text(text=m.content)],
                )
            )
        return contents

    async def generate(self, api_key: str, request: GenerationRequest) -> GenerationResponse:
        try:
            client = genai.Client(api_key=api_key)
            config = genai_types.GenerateContentConfig(
                system_instruction=request.system_prompt,
                temperature=request.temperature,
                max_output_tokens=request.max_tokens,
            )
            model_name = request.model_id.removeprefix("models/")
            resp = await client.aio.models.generate_content(
                model=model_name,
                contents=self._build_contents(request),
                config=config,
            )
            usage = resp.usage_metadata
            return GenerationResponse(
                content=resp.text or "",
                provider_slug=self.provider_slug,
                model_id=request.model_id,
                input_tokens=(usage.prompt_token_count or 0) if usage else 0,
                output_tokens=(usage.candidates_token_count or 0) if usage else 0,
                cached_tokens=(usage.cached_content_token_count or 0) if usage else 0,
                usage_source="provider_reported" if usage else "estimated",
            )
        except Exception as exc:
            raise self.normalize_error(exc) from exc

    async def stream(self, api_key: str, request: GenerationRequest) -> AsyncGenerator[StreamChunk, None]:
        try:
            client = genai.Client(api_key=api_key)
            config = genai_types.GenerateContentConfig(
                system_instruction=request.system_prompt,
                temperature=request.temperature,
                max_output_tokens=request.max_tokens,
            )
            input_tokens = 0
            output_tokens = 0
            cached_tokens = 0
            model_name = request.model_id.removeprefix("models/")
            stream = await client.aio.models.generate_content_stream(
                model=model_name,
                contents=self._build_contents(request),
                config=config,
            )
            async for chunk in stream:
                if chunk.usage_metadata:
                    input_tokens = chunk.usage_metadata.prompt_token_count or input_tokens
                    output_tokens = chunk.usage_metadata.candidates_token_count or output_tokens
                    cached_tokens = chunk.usage_metadata.cached_content_token_count or cached_tokens
                if chunk.text:
                    yield StreamChunk(delta_text=chunk.text)
            yield StreamChunk(
                delta_text="",
                is_final=True,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cached_tokens=cached_tokens,
                usage_source="provider_reported" if (input_tokens or output_tokens) else "estimated",
            )
        except Exception as exc:
            raise self.normalize_error(exc) from exc

    def normalize_error(self, exc: Exception) -> ProviderError:
        if isinstance(exc, ProviderError):
            return exc
        if isinstance(exc, genai_errors.APIError):
            code = getattr(exc, "code", None)
            msg = str(exc)
            lower = msg.lower()
            if code in (401, 403) or "api_key_invalid" in lower or "permission_denied" in lower:
                return ProviderError(
                    "Invalid or unauthorized Gemini API key.",
                    self.provider_slug,
                    "auth_error",
                    code or 401,
                    False,
                )
            if code == 429:
                if "quota" in lower or "resource_exhausted" in lower:
                    return ProviderError(
                        "Gemini API quota exhausted or billing limit reached.",
                        self.provider_slug,
                        "quota_exhausted",
                        429,
                        True,
                    )
                return ProviderError(
                    "Gemini rate limit reached. Please retry shortly.",
                    self.provider_slug,
                    "rate_limit",
                    429,
                    True,
                )
            if code == 404:
                return ProviderError(
                    f"Requested Gemini model is unavailable ({msg}).",
                    self.provider_slug,
                    "model_unavailable",
                    404,
                    True,
                )
            if code and code >= 500:
                return ProviderError("Gemini service error.", self.provider_slug, "outage", code, True)
            return ProviderError(f"Gemini API error: {msg}", self.provider_slug, "invalid_request", code, False)
        return ProviderError(f"Gemini error: {exc}", self.provider_slug, "network_error", None, True)
