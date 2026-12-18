import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.conversation import Conversation, Message


async def create_conversation(
    db: AsyncSession,
    *,
    project_id: str,
    user_id: str,
    title: str = "New Conversation",
    provider_slug: str | None = None,
    model_id: str | None = None,
) -> Conversation:
    conv = Conversation(
        project_id=project_id,
        user_id=user_id,
        title=title.strip() or "New Conversation",
        active_provider_slug=provider_slug,
        active_model_id=model_id,
    )
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


async def list_conversations(
    db: AsyncSession,
    *,
    user_id: str,
    project_id: str | None = None,
    search: str | None = None,
) -> list[Conversation]:
    stmt = select(Conversation).where(Conversation.user_id == user_id)
    if project_id:
        stmt = stmt.where(Conversation.project_id == project_id)
    if search:
        stmt = stmt.where(Conversation.title.ilike(f"%{search.strip()}%"))
    stmt = stmt.order_by(Conversation.updated_at.desc())
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def get_conversation_for_user(
    db: AsyncSession, *, user_id: str, conversation_id: str, with_messages: bool = True
) -> Conversation | None:
    stmt = select(Conversation).where(
        Conversation.id == conversation_id, Conversation.user_id == user_id
    )
    if with_messages:
        stmt = stmt.options(selectinload(Conversation.messages))
    res = await db.execute(stmt)
    return res.scalar_one_or_none()


async def rename_conversation(
    db: AsyncSession, conv: Conversation, title: str
) -> Conversation:
    conv.title = title.strip() or conv.title
    await db.commit()
    await db.refresh(conv)
    return conv


async def delete_conversation(db: AsyncSession, conv: Conversation) -> None:
    await db.delete(conv)
    await db.commit()


async def add_message(
    db: AsyncSession,
    *,
    conversation_id: str,
    role: str,
    content: str,
    provider_slug: str | None = None,
    model_id: str | None = None,
    status: str = "completed",
    input_tokens: int = 0,
    output_tokens: int = 0,
    attachments: list[str] | None = None,
    error_message: str | None = None,
) -> Message:
    msg = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        provider_slug=provider_slug,
        model_id=model_id,
        status=status,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        attachments_json=json.dumps(attachments or []),
        error_message=error_message,
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return msg
