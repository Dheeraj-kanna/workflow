from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.telemetry import ModelSwitchEvent, UsageRecord
from app.services.model_registry_service import get_model_by_slug_and_id


async def calculate_cost(
    db: AsyncSession,
    *,
    provider_slug: str,
    model_id: str,
    input_tokens: int,
    output_tokens: int,
) -> tuple[float, str]:
    model = await get_model_by_slug_and_id(db, provider_slug, model_id)
    if not model:
        return 0.0, "unavailable"
    cost = (
        (input_tokens / 1_000_000.0) * model.input_cost_per_1m_usd
        + (output_tokens / 1_000_000.0) * model.output_cost_per_1m_usd
    )
    return round(cost, 6), "estimated"


async def record_usage(
    db: AsyncSession,
    *,
    user_id: str,
    provider_slug: str,
    model_id: str,
    project_id: str | None = None,
    conversation_id: str | None = None,
    input_tokens: int = 0,
    output_tokens: int = 0,
    cached_tokens: int = 0,
    usage_source: str = "provider_reported",
    duration_ms: int = 0,
    status: str = "success",
    error_code: str | None = None,
    error_message: str | None = None,
) -> UsageRecord:
    estimated_cost, cost_source = await calculate_cost(
        db,
        provider_slug=provider_slug,
        model_id=model_id,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )
    rec = UsageRecord(
        user_id=user_id,
        project_id=project_id,
        conversation_id=conversation_id,
        provider_slug=provider_slug,
        model_id=model_id,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached_tokens,
        estimated_cost_usd=estimated_cost,
        usage_source=usage_source if (input_tokens or output_tokens) else "unavailable",
        cost_source=cost_source if (input_tokens or output_tokens) else "unavailable",
        duration_ms=duration_ms,
        status=status,
        error_code=error_code,
        error_message=error_message,
    )
    db.add(rec)
    await db.commit()
    await db.refresh(rec)
    return rec


async def get_usage_analytics(db: AsyncSession, user_id: str, days: int = 30) -> dict:
    since = datetime.now(UTC) - timedelta(days=days)
    stmt = (
        select(UsageRecord)
        .where(UsageRecord.user_id == user_id, UsageRecord.created_at >= since)
        .order_by(UsageRecord.created_at.desc())
    )
    res = await db.execute(stmt)
    records = list(res.scalars().all())

    total_input = sum(r.input_tokens for r in records)
    total_output = sum(r.output_tokens for r in records)
    total_cost = round(sum(r.estimated_cost_usd for r in records), 6)
    total_requests = len(records)
    failed_requests = sum(1 for r in records if r.status == "failed")
    rate_limited_requests = sum(
        1 for r in records if r.error_code in ("rate_limit", "quota_exhausted")
    )

    by_provider: dict[str, dict] = {}
    by_model: dict[str, dict] = {}
    by_day: dict[str, dict] = {}

    for r in records:
        p = by_provider.setdefault(
            r.provider_slug,
            {"provider": r.provider_slug, "requests": 0, "input_tokens": 0, "output_tokens": 0, "estimated_cost_usd": 0.0},
        )
        p["requests"] += 1
        p["input_tokens"] += r.input_tokens
        p["output_tokens"] += r.output_tokens
        p["estimated_cost_usd"] = round(p["estimated_cost_usd"] + r.estimated_cost_usd, 6)

        m_key = f"{r.provider_slug}:{r.model_id}"
        m = by_model.setdefault(
            m_key,
            {"provider": r.provider_slug, "model_id": r.model_id, "requests": 0, "input_tokens": 0, "output_tokens": 0, "estimated_cost_usd": 0.0},
        )
        m["requests"] += 1
        m["input_tokens"] += r.input_tokens
        m["output_tokens"] += r.output_tokens
        m["estimated_cost_usd"] = round(m["estimated_cost_usd"] + r.estimated_cost_usd, 6)

        day_key = r.created_at.strftime("%Y-%m-%d")
        d = by_day.setdefault(
            day_key,
            {"date": day_key, "requests": 0, "tokens": 0, "estimated_cost_usd": 0.0},
        )
        d["requests"] += 1
        d["tokens"] += r.input_tokens + r.output_tokens
        d["estimated_cost_usd"] = round(d["estimated_cost_usd"] + r.estimated_cost_usd, 6)

    return {
        "period_days": days,
        "summary": {
            "total_requests": total_requests,
            "failed_requests": failed_requests,
            "rate_limited_requests": rate_limited_requests,
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "estimated_cost_usd": total_cost,
            "cost_note": "Estimated from timestamped model pricing tables; verify final billing in provider console.",
        },
        "by_provider": list(by_provider.values()),
        "by_model": list(by_model.values()),
        "daily_trend": sorted(by_day.values(), key=lambda x: x["date"]),
    }


async def list_request_history(
    db: AsyncSession, user_id: str, status_filter: str | None = None, limit: int = 100
) -> list[UsageRecord]:
    stmt = select(UsageRecord).where(UsageRecord.user_id == user_id)
    if status_filter:
        stmt = stmt.where(UsageRecord.status == status_filter)
    stmt = stmt.order_by(UsageRecord.created_at.desc()).limit(limit)
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def list_model_switch_events(
    db: AsyncSession, user_id: str, limit: int = 50
) -> list[ModelSwitchEvent]:
    stmt = (
        select(ModelSwitchEvent)
        .where(ModelSwitchEvent.user_id == user_id)
        .order_by(ModelSwitchEvent.created_at.desc())
        .limit(limit)
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())
