from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.providers.base import ProviderError
from app.schemas import ProviderConnectRequest
from app.services.model_registry_service import list_providers
from app.services.provider_service import (
    connect_provider,
    disconnect_provider,
    discover_provider_models,
    list_user_connections,
    validate_existing_connection,
)

router = APIRouter(prefix="/providers", tags=["providers"])


def _serialize_connection(c) -> dict:
    return {
        "id": c.id,
        "provider_slug": c.provider.slug,
        "provider_name": c.provider.name,
        "label": c.label,
        "connection_type": c.connection_type,
        "masked_key": c.masked_key,
        "status": c.status,
        "last_validated_at": c.last_validated_at,
        "last_error": c.last_error,
        "is_default": c.is_default,
        "created_at": c.created_at,
    }


@router.get("")
async def get_provider_definitions(db: AsyncSession = Depends(get_db)):
    providers = await list_providers(db)
    return {
        "providers": [
            {
                "id": p.id,
                "slug": p.slug,
                "name": p.name,
                "auth_type": p.auth_type,
                "is_supported": p.is_supported,
                "description": p.description,
                "docs_url": p.docs_url,
            }
            for p in providers
        ]
    }


@router.get("/connections")
async def get_connections(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    conns = await list_user_connections(db, user.id)
    return {"connections": [_serialize_connection(c) for c in conns]}


@router.post("/connections", status_code=status.HTTP_201_CREATED)
async def create_or_update_connection(
    body: ProviderConnectRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        conn = await connect_provider(
            db,
            user_id=user.id,
            provider_slug=body.provider_slug,
            api_key=body.api_key,
            label=body.label,
            validate_live=body.validate_live,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"connection": _serialize_connection(conn)}


@router.post("/connections/{connection_id}/validate")
async def validate_connection(
    connection_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        conn = await validate_existing_connection(
            db, user_id=user.id, connection_id=connection_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {"connection": _serialize_connection(conn)}


@router.post("/connections/{connection_id}/discover")
async def discover_models(
    connection_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        models = await discover_provider_models(
            db, user_id=user.id, connection_id=connection_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message) from exc
    return {
        "discovered_count": len(models),
        "models": [
            {
                "id": m.id,
                "model_id": m.model_id,
                "display_name": m.display_name,
                "provider_slug": m.provider.slug,
                "context_window": m.context_window,
            }
            for m in models
        ],
    }


@router.delete("/connections/{connection_id}")
async def delete_connection(
    connection_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    deleted = await disconnect_provider(db, user_id=user.id, connection_id=connection_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found.")
    return {"ok": True}
