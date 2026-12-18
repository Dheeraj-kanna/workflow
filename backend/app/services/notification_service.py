import json
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.telemetry import Notification


async def create_notification(
    db: AsyncSession,
    *,
    user_id: str,
    category: str,
    title: str,
    message: str,
    metadata: dict[str, Any] | None = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        category=category,
        title=title,
        message=message,
        metadata_json=json.dumps(metadata or {}),
    )
    db.add(notif)
    await db.flush()
    return notif


async def list_notifications(
    db: AsyncSession, user_id: str, unread_only: bool = False, limit: int = 50
) -> list[Notification]:
    stmt = select(Notification).where(Notification.user_id == user_id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    stmt = stmt.order_by(Notification.created_at.desc()).limit(limit)
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def mark_notification_read(
    db: AsyncSession, user_id: str, notification_id: str
) -> bool:
    stmt = (
        update(Notification)
        .where(Notification.id == notification_id, Notification.user_id == user_id)
        .values(is_read=True)
    )
    res = await db.execute(stmt)
    await db.commit()
    return (res.rowcount or 0) > 0


async def mark_all_read(db: AsyncSession, user_id: str) -> int:
    stmt = (
        update(Notification)
        .where(Notification.user_id == user_id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    res = await db.execute(stmt)
    await db.commit()
    return res.rowcount or 0
