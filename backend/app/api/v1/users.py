import json

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas import UserProfileUpdate, UserSettingsUpdate
from app.services.user_service import (
    get_user_with_settings,
    update_user_profile,
    update_user_settings,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
async def get_me(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    pair = await get_user_with_settings(db, user.id)
    u, s = pair  # type: ignore[misc]
    return {
        "id": u.id,
        "email": u.email,
        "name": u.name,
        "avatar_url": u.avatar_url,
        "auth_provider": u.auth_provider,
        "created_at": u.created_at,
        "settings": {
            "theme": s.theme,
            "default_provider_slug": s.default_provider_slug,
            "default_model_id": s.default_model_id,
            "routing_mode": s.routing_mode,
            "auto_fallback_enabled": s.auto_fallback_enabled,
            "require_fallback_confirmation": s.require_fallback_confirmation,
            "preferred_fallback_providers": json.loads(s.preferred_fallback_providers_json),
            "max_estimated_request_cost_usd": s.max_estimated_request_cost_usd,
        },
    }


@router.patch("/me")
async def patch_profile(
    body: UserProfileUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    updated = await update_user_profile(db, user, name=body.name, avatar_url=body.avatar_url)
    return {
        "id": updated.id,
        "email": updated.email,
        "name": updated.name,
        "avatar_url": updated.avatar_url,
    }


@router.patch("/me/settings")
async def patch_settings(
    body: UserSettingsUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    s = await update_user_settings(
        db,
        user.id,
        theme=body.theme,
        default_provider_slug=body.default_provider_slug,
        default_model_id=body.default_model_id,
        routing_mode=body.routing_mode,
        auto_fallback_enabled=body.auto_fallback_enabled,
        require_fallback_confirmation=body.require_fallback_confirmation,
        preferred_fallback_providers=body.preferred_fallback_providers,
        max_estimated_request_cost_usd=body.max_estimated_request_cost_usd,
    )
    return {
        "theme": s.theme,
        "default_provider_slug": s.default_provider_slug,
        "default_model_id": s.default_model_id,
        "routing_mode": s.routing_mode,
        "auto_fallback_enabled": s.auto_fallback_enabled,
        "require_fallback_confirmation": s.require_fallback_confirmation,
        "preferred_fallback_providers": json.loads(s.preferred_fallback_providers_json),
        "max_estimated_request_cost_usd": s.max_estimated_request_cost_usd,
    }
