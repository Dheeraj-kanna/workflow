import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserSettings
from app.services.auth_service import ensure_user_settings


async def get_user_with_settings(db: AsyncSession, user_id: str) -> tuple[User, UserSettings] | None:
    res = await db.execute(select(User).where(User.id == user_id))
    user = res.scalar_one_or_none()
    if not user:
        return None
    settings = await ensure_user_settings(db, user.id)
    await db.commit()
    return user, settings


async def update_user_profile(
    db: AsyncSession, user: User, *, name: str | None = None, avatar_url: str | None = None
) -> User:
    if name is not None and name.strip():
        user.name = name.strip()
    if avatar_url is not None:
        user.avatar_url = avatar_url.strip() or None
    await db.commit()
    await db.refresh(user)
    return user


async def update_user_settings(
    db: AsyncSession,
    user_id: str,
    *,
    theme: str | None = None,
    default_provider_slug: str | None = None,
    default_model_id: str | None = None,
    routing_mode: str | None = None,
    auto_fallback_enabled: bool | None = None,
    require_fallback_confirmation: bool | None = None,
    preferred_fallback_providers: list[str] | None = None,
    max_estimated_request_cost_usd: float | None = None,
) -> UserSettings:
    settings = await ensure_user_settings(db, user_id)
    if theme in ("dark", "light"):
        settings.theme = theme
    if default_provider_slug is not None:
        settings.default_provider_slug = default_provider_slug or None
    if default_model_id is not None:
        settings.default_model_id = default_model_id or None
    if routing_mode in ("manual", "assisted_auto"):
        settings.routing_mode = routing_mode
    if auto_fallback_enabled is not None:
        settings.auto_fallback_enabled = auto_fallback_enabled
    if require_fallback_confirmation is not None:
        settings.require_fallback_confirmation = require_fallback_confirmation
    if preferred_fallback_providers is not None:
        settings.preferred_fallback_providers_json = json.dumps(preferred_fallback_providers)
    if max_estimated_request_cost_usd is not None:
        settings.max_estimated_request_cost_usd = (
            max_estimated_request_cost_usd if max_estimated_request_cost_usd > 0 else None
        )
    await db.commit()
    await db.refresh(settings)
    return settings
