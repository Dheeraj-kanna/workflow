import time
from collections.abc import AsyncGenerator
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt_secret
from app.models.conversation import Conversation
from app.models.project import Project
from app.models.user import UserSettings
from app.providers.base import GenerationRequest, ProviderError
from app.providers.registry import provider_registry
from app.services.context_engine import assemble_project_context, estimate_tokens
from app.services.fallback_manager import record_model_switch, select_fallback_candidate
from app.services.model_registry_service import get_model_by_slug_and_id
from app.services.provider_service import get_user_connection_by_provider
from app.services.usage_service import calculate_cost, record_usage


@dataclass
class RouteTarget:
    provider_slug: str
    model_id: str
    api_key: str
    context_window: int
    max_output_tokens: int


async def resolve_route_target(
    db: AsyncSession,
    *,
    user_id: str,
    user_settings: UserSettings,
    requested_provider: str | None,
    requested_model: str | None,
) -> RouteTarget:
    provider_slug = requested_provider or user_settings.default_provider_slug
    model_id = requested_model or user_settings.default_model_id

    if not provider_slug or not model_id:
        raise ValueError("Please select a provider and model before sending a message.")

    conn = await get_user_connection_by_provider(db, user_id, provider_slug)
    if not conn:
        raise ValueError(
            f"No connected API key found for '{provider_slug}'. Connect it in Provider Hub."
        )
    if conn.status == "invalid":
        raise ValueError(
            f"Your '{provider_slug}' API key is marked invalid. Please update it in Provider Hub."
        )

    model_info = await get_model_by_slug_and_id(db, provider_slug, model_id)
    context_window = model_info.context_window if model_info else 128000
    max_output = model_info.max_output_tokens if model_info else 4096

    return RouteTarget(
        provider_slug=provider_slug,
        model_id=model_id,
        api_key=decrypt_secret(conn.encrypted_credentials),
        context_window=context_window,
        max_output_tokens=min(4096, max_output),
    )


async def stream_routed_chat(
    db: AsyncSession,
    *,
    user_id: str,
    user_settings: UserSettings,
    project: Project,
    conversation: Conversation,
    user_prompt: str,
    requested_provider: str | None = None,
    requested_model: str | None = None,
    attached_file_ids: list[str] | None = None,
) -> AsyncGenerator[dict, None]:
    """
    Execute a routed streaming chat request with context assembly, cost guardrails,
    usage recording, and automatic fallback on eligible provider failures.
    Yields structured SSE event dicts.
    """
    target = await resolve_route_target(
        db,
        user_id=user_id,
        user_settings=user_settings,
        requested_provider=requested_provider,
        requested_model=requested_model,
    )

    context = await assemble_project_context(
        db,
        project=project,
        conversation_id=conversation.id,
        user_prompt=user_prompt,
        target_context_window=target.context_window,
        max_output_tokens=target.max_output_tokens,
        attached_file_ids=attached_file_ids,
    )

    # Optional max estimated request cost guardrail
    if user_settings.max_estimated_request_cost_usd is not None:
        est_cost, _ = await calculate_cost(
            db,
            provider_slug=target.provider_slug,
            model_id=target.model_id,
            input_tokens=context.estimated_input_tokens,
            output_tokens=1000,
        )
        if est_cost > user_settings.max_estimated_request_cost_usd:
            raise ValueError(
                f"Estimated request cost (${est_cost:.4f}) exceeds your configured limit "
                f"(${user_settings.max_estimated_request_cost_usd:.4f})."
            )

    yield {
        "type": "context_prepared",
        "provider": target.provider_slug,
        "model": target.model_id,
        "estimated_input_tokens": context.estimated_input_tokens,
        "included_files": context.included_files,
        "included_instructions": context.included_instructions_count,
        "included_memories": context.included_memories_count,
    }

    gen_req = GenerationRequest(
        model_id=target.model_id,
        messages=context.messages,
        system_prompt=context.system_prompt,
        max_tokens=target.max_output_tokens,
    )

    active_provider = target.provider_slug
    active_model = target.model_id
    active_key = target.api_key
    was_fallback = False

    start = time.monotonic()
    full_text_parts: list[str] = []
    input_tokens = context.estimated_input_tokens
    output_tokens = 0
    cached_tokens = 0
    usage_source = "estimated"

    for attempt in range(2):
        adapter = provider_registry.get(active_provider)
        try:
            async for chunk in adapter.stream(active_key, gen_req):
                if chunk.delta_text:
                    full_text_parts.append(chunk.delta_text)
                    yield {"type": "delta", "text": chunk.delta_text}
                if chunk.is_final:
                    if chunk.input_tokens:
                        input_tokens = chunk.input_tokens
                    if chunk.output_tokens:
                        output_tokens = chunk.output_tokens
                    else:
                        output_tokens = estimate_tokens("".join(full_text_parts))
                    cached_tokens = chunk.cached_tokens
                    usage_source = chunk.usage_source

            duration_ms = int((time.monotonic() - start) * 1000)
            await record_usage(
                db,
                user_id=user_id,
                provider_slug=active_provider,
                model_id=active_model,
                project_id=project.id,
                conversation_id=conversation.id,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cached_tokens=cached_tokens,
                usage_source=usage_source,
                duration_ms=duration_ms,
                status="fallback_success" if was_fallback else "success",
            )
            yield {
                "type": "done",
                "provider": active_provider,
                "model": active_model,
                "content": "".join(full_text_parts),
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "usage_source": usage_source,
                "was_fallback": was_fallback,
                "duration_ms": duration_ms,
            }
            return

        except ProviderError as err:
            duration_ms = int((time.monotonic() - start) * 1000)
            if err.error_type == "auth_error":
                conn = await get_user_connection_by_provider(db, user_id, active_provider)
                if conn:
                    conn.status = "invalid"
                    conn.last_error = err.message
                    await db.flush()

            await record_usage(
                db,
                user_id=user_id,
                provider_slug=active_provider,
                model_id=active_model,
                project_id=project.id,
                conversation_id=conversation.id,
                input_tokens=0,
                output_tokens=0,
                usage_source="unavailable",
                duration_ms=duration_ms,
                status="failed",
                error_code=err.error_type,
                error_message=err.message,
            )

            # Attempt fallback only when explicitly enabled in user_settings
            if attempt == 0 and not full_text_parts and user_settings.auto_fallback_enabled:
                candidate = await select_fallback_candidate(
                    db,
                    user_id=user_id,
                    user_settings=user_settings,
                    failed_provider=active_provider,
                    failed_model=active_model,
                    error=err,
                )
                if candidate:
                    fb_provider, fb_model, fb_enc_key = candidate
                    await record_model_switch(
                        db,
                        user_id=user_id,
                        project_id=project.id,
                        conversation_id=conversation.id,
                        from_provider=active_provider,
                        from_model=active_model,
                        to_provider=fb_provider,
                        to_model=fb_model,
                        reason=err.error_type,
                        was_automatic=True,
                        details=err.message,
                    )
                    yield {
                        "type": "fallback",
                        "from_provider": active_provider,
                        "from_model": active_model,
                        "to_provider": fb_provider,
                        "to_model": fb_model,
                        "reason": err.error_type,
                        "message": err.message,
                    }
                    active_provider = fb_provider
                    active_model = fb_model
                    active_key = decrypt_secret(fb_enc_key)
                    gen_req = GenerationRequest(
                        model_id=active_model,
                        messages=context.messages,
                        system_prompt=context.system_prompt,
                        max_tokens=target.max_output_tokens,
                    )
                    was_fallback = True
                    continue

            yield {
                "type": "error",
                "error_type": err.error_type,
                "message": f"[{active_provider}/{active_model}] {err.message}",
                "partial_content": "".join(full_text_parts),
                "provider": active_provider,
                "model": active_model,
            }
            return
