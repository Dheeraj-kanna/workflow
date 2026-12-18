from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.provider import AIModel, ModelCapability, ProviderDefinition

SEED_PROVIDERS = [
    {
        "slug": "openai",
        "name": "OpenAI",
        "auth_type": "api_key",
        "is_supported": True,
        "description": "Connect your OpenAI API key for GPT-4o, GPT-4.1, and o-series reasoning models.",
        "docs_url": "https://platform.openai.com/api-keys",
        "models": [
            {
                "model_id": "gpt-4o",
                "display_name": "GPT-4o",
                "context_window": 128000,
                "max_output_tokens": 16384,
                "input_cost_per_1m_usd": 2.50,
                "output_cost_per_1m_usd": 10.00,
                "tier": "flagship",
                "capabilities": ["streaming", "vision", "coding", "tools", "json_mode"],
            },
            {
                "model_id": "gpt-4o-mini",
                "display_name": "GPT-4o Mini",
                "context_window": 128000,
                "max_output_tokens": 16384,
                "input_cost_per_1m_usd": 0.15,
                "output_cost_per_1m_usd": 0.60,
                "tier": "fast",
                "capabilities": ["streaming", "vision", "coding", "tools", "json_mode"],
            },
            {
                "model_id": "gpt-4.1",
                "display_name": "GPT-4.1",
                "context_window": 1000000,
                "max_output_tokens": 32768,
                "input_cost_per_1m_usd": 2.00,
                "output_cost_per_1m_usd": 8.00,
                "tier": "flagship",
                "capabilities": ["streaming", "vision", "coding", "reasoning", "tools", "json_mode"],
            },
        ],
    },
    {
        "slug": "gemini",
        "name": "Google Gemini",
        "auth_type": "api_key",
        "is_supported": True,
        "description": "Connect your Google AI Studio Gemini API key for Gemini 2.5 Pro and Flash models.",
        "docs_url": "https://aistudio.google.com/apikey",
        "models": [
            {
                "model_id": "gemini-2.5-flash",
                "display_name": "Gemini 2.5 Flash",
                "context_window": 1000000,
                "max_output_tokens": 65536,
                "input_cost_per_1m_usd": 0.15,
                "output_cost_per_1m_usd": 0.60,
                "tier": "fast",
                "capabilities": ["streaming", "vision", "coding", "reasoning", "tools"],
            },
            {
                "model_id": "gemini-2.5-pro",
                "display_name": "Gemini 2.5 Pro",
                "context_window": 1000000,
                "max_output_tokens": 65536,
                "input_cost_per_1m_usd": 1.25,
                "output_cost_per_1m_usd": 10.00,
                "tier": "flagship",
                "capabilities": ["streaming", "vision", "coding", "reasoning", "tools"],
            },
        ],
    },
    {
        "slug": "anthropic",
        "name": "Anthropic Claude",
        "auth_type": "api_key",
        "is_supported": True,
        "description": "Connect your Anthropic API key for Claude Sonnet and Haiku models.",
        "docs_url": "https://console.anthropic.com/settings/keys",
        "models": [
            {
                "model_id": "claude-sonnet-4-20250514",
                "display_name": "Claude Sonnet 4",
                "context_window": 200000,
                "max_output_tokens": 16384,
                "input_cost_per_1m_usd": 3.00,
                "output_cost_per_1m_usd": 15.00,
                "tier": "flagship",
                "capabilities": ["streaming", "vision", "coding", "reasoning", "tools"],
            },
            {
                "model_id": "claude-3-5-haiku-latest",
                "display_name": "Claude 3.5 Haiku",
                "context_window": 200000,
                "max_output_tokens": 8192,
                "input_cost_per_1m_usd": 0.80,
                "output_cost_per_1m_usd": 4.00,
                "tier": "fast",
                "capabilities": ["streaming", "coding", "tools"],
            },
        ],
    },
    {
        "slug": "ollama",
        "name": "Ollama (Local)",
        "auth_type": "local",
        "is_supported": False,
        "description": "Local model runner integration planned for future release.",
        "docs_url": "https://ollama.com",
        "models": [],
    },
    {
        "slug": "openrouter",
        "name": "OpenRouter",
        "auth_type": "unsupported",
        "is_supported": False,
        "description": "Multi-provider aggregator planned for future adapter release.",
        "docs_url": "https://openrouter.ai",
        "models": [],
    },
]


async def seed_providers_and_models(db: AsyncSession) -> None:
    """Idempotently seed provider definitions, models, capabilities, and pricing."""
    now = datetime.now(UTC)
    for p_data in SEED_PROVIDERS:
        res = await db.execute(
            select(ProviderDefinition).where(ProviderDefinition.slug == p_data["slug"])
        )
        provider = res.scalar_one_or_none()
        if not provider:
            provider = ProviderDefinition(
                slug=p_data["slug"],
                name=p_data["name"],
                auth_type=p_data["auth_type"],
                is_supported=p_data["is_supported"],
                description=p_data["description"],
                docs_url=p_data["docs_url"],
            )
            db.add(provider)
            await db.flush()

        for m_data in p_data["models"]:
            m_res = await db.execute(
                select(AIModel).where(
                    AIModel.provider_id == provider.id,
                    AIModel.model_id == m_data["model_id"],
                )
            )
            model = m_res.scalar_one_or_none()
            if not model:
                model = AIModel(
                    provider_id=provider.id,
                    model_id=m_data["model_id"],
                    display_name=m_data["display_name"],
                    context_window=m_data["context_window"],
                    max_output_tokens=m_data["max_output_tokens"],
                    input_cost_per_1m_usd=m_data["input_cost_per_1m_usd"],
                    output_cost_per_1m_usd=m_data["output_cost_per_1m_usd"],
                    pricing_updated_at=now,
                    tier=m_data["tier"],
                )
                db.add(model)
                await db.flush()

                for cap in m_data["capabilities"]:
                    db.add(ModelCapability(model_db_id=model.id, capability=cap, supported=True))
    await db.commit()


async def list_providers(db: AsyncSession) -> list[ProviderDefinition]:
    res = await db.execute(
        select(ProviderDefinition).order_by(ProviderDefinition.is_supported.desc(), ProviderDefinition.name)
    )
    return list(res.scalars().all())


async def list_models(
    db: AsyncSession, provider_slug: str | None = None
) -> list[AIModel]:
    stmt = (
        select(AIModel)
        .join(ProviderDefinition, AIModel.provider_id == ProviderDefinition.id)
        .options(selectinload(AIModel.provider), selectinload(AIModel.capabilities))
        .where(AIModel.is_active.is_(True))
    )
    if provider_slug:
        stmt = stmt.where(ProviderDefinition.slug == provider_slug)
    stmt = stmt.order_by(ProviderDefinition.name, AIModel.display_name)
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def get_model_by_slug_and_id(
    db: AsyncSession, provider_slug: str, model_id: str
) -> AIModel | None:
    stmt = (
        select(AIModel)
        .join(ProviderDefinition, AIModel.provider_id == ProviderDefinition.id)
        .options(selectinload(AIModel.provider), selectinload(AIModel.capabilities))
        .where(ProviderDefinition.slug == provider_slug, AIModel.model_id == model_id)
    )
    res = await db.execute(stmt)
    return res.scalar_one_or_none()
