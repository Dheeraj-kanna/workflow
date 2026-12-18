import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.telemetry import ActivityLog


async def log_activity(
    db: AsyncSession,
    *,
    user_id: str,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    project_id: str | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> ActivityLog:
    entry = ActivityLog(
        user_id=user_id,
        project_id=project_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details_json=json.dumps(details or {}),
        ip_address=ip_address,
    )
    db.add(entry)
    await db.flush()
    return entry


async def list_user_audit_logs(
    db: AsyncSession, user_id: str, limit: int = 50
) -> list[ActivityLog]:
    stmt = (
        select(ActivityLog)
        .where(ActivityLog.user_id == user_id)
        .order_by(ActivityLog.created_at.desc())
        .limit(limit)
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())
