import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas import ConversationCreate, ConversationRename
from app.services.conversation_service import (
    create_conversation,
    delete_conversation,
    get_conversation_for_user,
    list_conversations,
    rename_conversation,
)
from app.services.project_service import get_project_for_user

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _serialize_conv(c, include_messages: bool = False) -> dict:
    data = {
        "id": c.id,
        "project_id": c.project_id,
        "title": c.title,
        "active_provider_slug": c.active_provider_slug,
        "active_model_id": c.active_model_id,
        "created_at": c.created_at,
        "updated_at": c.updated_at,
    }
    if include_messages:
        data["messages"] = [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "provider_slug": m.provider_slug,
                "model_id": m.model_id,
                "status": m.status,
                "input_tokens": m.input_tokens,
                "output_tokens": m.output_tokens,
                "attachments": json.loads(m.attachments_json or "[]"),
                "error_message": m.error_message,
                "created_at": m.created_at,
            }
            for m in c.messages
        ]
    return data


@router.get("")
async def get_conversations(
    project_id: str | None = None,
    search: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    convs = await list_conversations(
        db, user_id=user.id, project_id=project_id, search=search
    )
    return {"conversations": [_serialize_conv(c) for c in convs]}


@router.post("", status_code=status.HTTP_201_CREATED)
async def post_conversation(
    body: ConversationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=body.project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    conv = await create_conversation(
        db,
        project_id=project.id,
        user_id=user.id,
        title=body.title,
        provider_slug=body.provider_slug or project.default_provider_slug,
        model_id=body.model_id or project.default_model_id,
    )
    return {"conversation": _serialize_conv(conv)}


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await get_conversation_for_user(
        db, user_id=user.id, conversation_id=conversation_id, with_messages=True
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return {"conversation": _serialize_conv(conv, include_messages=True)}


@router.patch("/{conversation_id}")
async def patch_conversation(
    conversation_id: str,
    body: ConversationRename,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await get_conversation_for_user(
        db, user_id=user.id, conversation_id=conversation_id, with_messages=False
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    updated = await rename_conversation(db, conv, body.title)
    return {"conversation": _serialize_conv(updated)}


@router.delete("/{conversation_id}")
async def remove_conversation(
    conversation_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await get_conversation_for_user(
        db, user_id=user.id, conversation_id=conversation_id, with_messages=False
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    await delete_conversation(db, conv)
    return {"ok": True}
