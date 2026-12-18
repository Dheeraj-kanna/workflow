import json

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.telemetry import ModelSwitchEvent
from app.models.user import UserSettings
from app.providers.base import ProviderError
from app.services.model_registry_service import list_models
from app.services.notification_service import create_notification
from app.services.provider_service import get_user_connection_by_provider

FALLBACK_ELIGIBLE_ERROR_TYPES = {
    "rate_limit",
    "quota_exhausted",
    "outage",
    "network_error",
    "model_unavailable",
}


async def select_fallback_candidate(
    db: AsyncSession,
    *,
    user_id: str,
    user_settings: UserSettings,
    failed_provider: str,
    failed_model: str,
    error: ProviderError,
    required_capabilities: list[str] | None = None,
) -> tuple[str, str, str] | None:
    """
    Select a compatible fallback (provider_slug, model_id, encrypted_credentials)
    if auto-fallback is enabled and the error is fallback-eligible.
    Never switches on auth_error or invalid_request.
    """
    if not user_settings.auto_fallback_enabled:
        return None
    if not error.fallback_eligible or error.error_type not in FALLBACK_ELIGIBLE_ERROR_TYPES:
        return None

    try:
        preferred = json.loads(user_settings.preferred_fallback_providers_json)
    except Exception:
        preferred = ["openai", "gemini", "anthropic"]

    all_models = await list_models(db)
    req_caps = set(required_capabilities or ["streaming"])

    for provider_slug in preferred:
        if provider_slug == failed_provider:
            continue
        conn = await get_user_connection_by_provider(db, user_id, provider_slug)
        if not conn or conn.status != "connected":
            continue

        # Find a compatible active model on this connected provider
        candidates = [m for m in all_models if m.provider.slug == provider_slug]
        for m in candidates:
            caps = {c.capability for c in m.capabilities if c.supported}
            if req_caps.issubset(caps):
                return provider_slug, m.model_id, conn.encrypted_credentials

    return None


async def record_model_switch(
    db: AsyncSession,
    *,
    user_id: str,
    project_id: str | None,
    conversation_id: str | None,
    from_provider: str,
    from_model: str,
    to_provider: str,
    to_model: str,
    reason: str,
    was_automatic: bool,
    details: str | None = None,
) -> ModelSwitchEvent:
    ev = ModelSwitchEvent(
        user_id=user_id,
        project_id=project_id,
        conversation_id=conversation_id,
        from_provider=from_provider,
        from_model=from_model,
        to_provider=to_provider,
        to_model=to_model,
        reason=reason,
        was_automatic=was_automatic,
        details=details,
    )
    db.add(ev)
    if was_automatic:
        await create_notification(
            db,
            user_id=user_id,
            category="fallback",
            title="Automatic Model Fallback Triggered",
            message=(
                f"Switched from {from_provider}/{from_model} to {to_provider}/{to_model} "
                f"due to {reason}."
            ),
            metadata={
                "from_provider": from_provider,
                "from_model": from_model,
                "to_provider": to_provider,
                "to_model": to_model,
                "reason": reason,
            },
        )
    await db.commit()
    await db.refresh(ev)
    return ev
