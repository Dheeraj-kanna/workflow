from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.model_registry_service import list_models

router = APIRouter(prefix="/models", tags=["models"])


@router.get("")
async def get_models(
    provider_slug: str | None = None, db: AsyncSession = Depends(get_db)
):
    models = await list_models(db, provider_slug=provider_slug)
    return {
        "models": [
            {
                "id": m.id,
                "provider_slug": m.provider.slug,
                "provider_name": m.provider.name,
                "model_id": m.model_id,
                "display_name": m.display_name,
                "context_window": m.context_window,
                "max_output_tokens": m.max_output_tokens,
                "input_cost_per_1m_usd": m.input_cost_per_1m_usd,
                "output_cost_per_1m_usd": m.output_cost_per_1m_usd,
                "pricing_updated_at": m.pricing_updated_at,
                "tier": m.tier,
                "capabilities": [c.capability for c in m.capabilities if c.supported],
            }
            for m in models
        ]
    }
