from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.usage_service import (
    get_usage_analytics,
    list_model_switch_events,
    list_request_history,
)

router = APIRouter(prefix="/usage", tags=["usage"])


@router.get("/analytics")
async def analytics(
    days: int = Query(default=30, ge=1, le=365),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_usage_analytics(db, user.id, days=days)


@router.get("/history")
async def request_history(
    status_filter: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    records = await list_request_history(db, user.id, status_filter=status_filter, limit=limit)
    return {
        "history": [
            {
                "id": r.id,
                "provider_slug": r.provider_slug,
                "model_id": r.model_id,
                "project_id": r.project_id,
                "conversation_id": r.conversation_id,
                "input_tokens": r.input_tokens,
                "output_tokens": r.output_tokens,
                "cached_tokens": r.cached_tokens,
                "estimated_cost_usd": r.estimated_cost_usd,
                "actual_cost_usd": r.actual_cost_usd,
                "usage_source": r.usage_source,
                "cost_source": r.cost_source,
                "duration_ms": r.duration_ms,
                "status": r.status,
                "error_code": r.error_code,
                "error_message": r.error_message,
                "created_at": r.created_at,
            }
            for r in records
        ]
    }


@router.get("/switches")
async def model_switches(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    events = await list_model_switch_events(db, user.id)
    return {
        "switches": [
            {
                "id": e.id,
                "project_id": e.project_id,
                "conversation_id": e.conversation_id,
                "from_provider": e.from_provider,
                "from_model": e.from_model,
                "to_provider": e.to_provider,
                "to_model": e.to_model,
                "reason": e.reason,
                "was_automatic": e.was_automatic,
                "details": e.details,
                "created_at": e.created_at,
            }
            for e in events
        ]
    }
