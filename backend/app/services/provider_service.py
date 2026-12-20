from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import decrypt_secret, encrypt_secret, mask_secret
from app.models.provider import AIModel, ModelCapability, ProviderConnection, ProviderDefinition
from app.providers.registry import provider_registry
from app.services.audit_service import log_activity


async def list_user_connections(db: AsyncSession, user_id: str) -> list[ProviderConnection]:
    stmt = (
        select(ProviderConnection)
        .options(selectinload(ProviderConnection.provider))
        .where(ProviderConnection.user_id == user_id)
        .order_by(ProviderConnection.created_at.desc())
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def get_user_connection_by_provider(
    db: AsyncSession, user_id: str, provider_slug: str
) -> ProviderConnection | None:
    stmt = (
        select(ProviderConnection)
        .join(ProviderDefinition, ProviderConnection.provider_id == ProviderDefinition.id)
        .options(selectinload(ProviderConnection.provider))
        .where(
            ProviderConnection.user_id == user_id,
            ProviderDefinition.slug == provider_slug,
            ProviderConnection.status != "disconnected",
        )
        .order_by(
            ProviderConnection.is_default.desc(),
            ProviderConnection.updated_at.desc(),
            ProviderConnection.created_at.desc(),
        )
    )
    res = await db.execute(stmt)
    return res.scalars().first()


async def connect_provider(
    db: AsyncSession,
    *,
    user_id: str,
    provider_slug: str,
    api_key: str,
    label: str = "Default",
    validate_live: bool = True,
) -> ProviderConnection:
    p_res = await db.execute(
        select(ProviderDefinition).where(ProviderDefinition.slug == provider_slug)
    )
    provider = p_res.scalar_one_or_none()
    if not provider or not provider.is_supported:
        raise ValueError(f"Provider '{provider_slug}' is not supported for API connections.")

    clean_key = api_key.strip()
    if len(clean_key) < 8:
        raise ValueError("API key appears too short.")

    status_val = "connected"
    last_error: str | None = None
    validated_at: datetime | None = None

    if validate_live:
        adapter = provider_registry.get(provider_slug)
        is_valid, err_msg = await adapter.validate_connection(clean_key)
        validated_at = datetime.now(UTC)
        if not is_valid:
            raise ValueError(err_msg or f"{provider.name} API key validation failed.")

    # Clear previous default flag for this provider so the new/updated key is always active
    prev_conns = await db.execute(
        select(ProviderConnection).where(
            ProviderConnection.user_id == user_id,
            ProviderConnection.provider_id == provider.id,
        )
    )
    for prev in prev_conns.scalars().all():
        prev.is_default = False

    existing_res = await db.execute(
        select(ProviderConnection).where(
            ProviderConnection.user_id == user_id,
            ProviderConnection.provider_id == provider.id,
            ProviderConnection.label == label,
        )
    )
    conn = existing_res.scalar_one_or_none()
    if conn:
        conn.encrypted_credentials = encrypt_secret(clean_key)
        conn.masked_key = mask_secret(clean_key)
        conn.status = status_val
        conn.last_error = last_error
        conn.last_validated_at = validated_at
        conn.is_default = True
    else:
        conn = ProviderConnection(
            user_id=user_id,
            provider_id=provider.id,
            label=label,
            connection_type="api_key",
            encrypted_credentials=encrypt_secret(clean_key),
            masked_key=mask_secret(clean_key),
            status=status_val,
            last_error=last_error,
            last_validated_at=validated_at,
            is_default=True,
        )
        db.add(conn)

    await db.flush()
    await log_activity(
        db,
        user_id=user_id,
        action="provider.connected",
        resource_type="provider_connection",
        resource_id=conn.id,
        details={"provider": provider_slug, "status": status_val},
    )
    await db.commit()
    await db.refresh(conn)
    conn.provider = provider
    return conn


async def validate_existing_connection(
    db: AsyncSession, *, user_id: str, connection_id: str
) -> ProviderConnection:
    stmt = (
        select(ProviderConnection)
        .options(selectinload(ProviderConnection.provider))
        .where(ProviderConnection.id == connection_id, ProviderConnection.user_id == user_id)
    )
    res = await db.execute(stmt)
    conn = res.scalar_one_or_none()
    if not conn:
        raise ValueError("Provider connection not found.")

    api_key = decrypt_secret(conn.encrypted_credentials)
    adapter = provider_registry.get(conn.provider.slug)
    is_valid, err_msg = await adapter.validate_connection(api_key)
    conn.last_validated_at = datetime.now(UTC)
    conn.status = "connected" if is_valid else "invalid"
    conn.last_error = None if is_valid else (err_msg or "Validation failed")
    await db.commit()
    await db.refresh(conn)
    return conn


async def disconnect_provider(
    db: AsyncSession, *, user_id: str, connection_id: str
) -> bool:
    stmt = select(ProviderConnection).where(
        ProviderConnection.id == connection_id,
        ProviderConnection.user_id == user_id,
    )
    res = await db.execute(stmt)
    conn = res.scalar_one_or_none()
    if not conn:
        return False
    await db.delete(conn)
    await log_activity(
        db,
        user_id=user_id,
        action="provider.disconnected",
        resource_type="provider_connection",
        resource_id=connection_id,
    )
    await db.commit()
    return True


async def discover_provider_models(
    db: AsyncSession, *, user_id: str, connection_id: str
) -> list[AIModel]:
    stmt = (
        select(ProviderConnection)
        .options(selectinload(ProviderConnection.provider))
        .where(ProviderConnection.id == connection_id, ProviderConnection.user_id == user_id)
    )
    res = await db.execute(stmt)
    conn = res.scalar_one_or_none()
    if not conn:
        raise ValueError("Provider connection not found.")

    api_key = decrypt_secret(conn.encrypted_credentials)
    adapter = provider_registry.get(conn.provider.slug)
    discovered = await adapter.discover_models(api_key)

    added_or_existing: list[AIModel] = []
    for dm in discovered:
        m_res = await db.execute(
            select(AIModel)
            .options(selectinload(AIModel.provider), selectinload(AIModel.capabilities))
            .where(AIModel.provider_id == conn.provider_id, AIModel.model_id == dm.model_id)
        )
        existing = m_res.scalar_one_or_none()
        if existing:
            added_or_existing.append(existing)
        else:
            new_m = AIModel(
                provider_id=conn.provider_id,
                model_id=dm.model_id,
                display_name=dm.display_name,
                context_window=dm.context_window,
            )
            db.add(new_m)
            await db.flush()
            for cap in dm.capabilities:
                db.add(ModelCapability(model_db_id=new_m.id, capability=cap, supported=True))
            await db.flush()
            new_m.provider = conn.provider
            added_or_existing.append(new_m)

    await db.commit()
    return added_or_existing
