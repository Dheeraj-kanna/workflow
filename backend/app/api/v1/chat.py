import json

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.rate_limit import chat_rate_limiter, rate_limit_dependency
from app.models.user import User
from app.schemas import ChatStreamRequest
from app.services.auth_service import ensure_user_settings
from app.services.conversation_service import add_message, get_conversation_for_user
from app.services.fallback_manager import record_model_switch
from app.services.model_router import stream_routed_chat
from app.services.project_service import get_project_for_user

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/stream", dependencies=[Depends(rate_limit_dependency(chat_rate_limiter))])
async def chat_stream(
    body: ChatStreamRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await get_conversation_for_user(
        db, user_id=user.id, conversation_id=body.conversation_id, with_messages=False
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")

    project = await get_project_for_user(db, user_id=user.id, project_id=conv.project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    user_settings = await ensure_user_settings(db, user.id)

    target_provider = body.provider_slug or conv.active_provider_slug or project.default_provider_slug
    target_model = body.model_id or conv.active_model_id or project.default_model_id

    # Record manual model switch if user changed model mid-conversation
    if (
        conv.active_provider_slug
        and conv.active_model_id
        and target_provider
        and target_model
        and (conv.active_provider_slug != target_provider or conv.active_model_id != target_model)
    ):
        await record_model_switch(
            db,
            user_id=user.id,
            project_id=project.id,
            conversation_id=conv.id,
            from_provider=conv.active_provider_slug,
            from_model=conv.active_model_id,
            to_provider=target_provider,
            to_model=target_model,
            reason="manual",
            was_automatic=False,
        )

    # Persist user message immediately so it's never lost even if provider fails
    user_msg = await add_message(
        db,
        conversation_id=conv.id,
        role="user",
        content=body.prompt,
        provider_slug=target_provider,
        model_id=target_model,
        status="completed",
        attachments=body.attached_file_ids,
    )

    if conv.title == "New Conversation" and body.prompt.strip():
        conv.title = body.prompt.strip()[:60]
    if target_provider:
        conv.active_provider_slug = target_provider
    if target_model:
        conv.active_model_id = target_model
    await db.commit()

    async def event_generator():
        yield f"data: {json.dumps({'type': 'user_message_saved', 'message_id': user_msg.id})}\n\n"
        try:
            async for event in stream_routed_chat(
                db,
                user_id=user.id,
                user_settings=user_settings,
                project=project,
                conversation=conv,
                user_prompt=body.prompt,
                requested_provider=target_provider,
                requested_model=target_model,
                attached_file_ids=body.attached_file_ids,
            ):
                if event["type"] == "done":
                    assistant_msg = await add_message(
                        db,
                        conversation_id=conv.id,
                        role="assistant",
                        content=event["content"],
                        provider_slug=event["provider"],
                        model_id=event["model"],
                        status="completed",
                        input_tokens=event["input_tokens"],
                        output_tokens=event["output_tokens"],
                    )
                    conv.active_provider_slug = event["provider"]
                    conv.active_model_id = event["model"]
                    await db.commit()
                    event["message_id"] = assistant_msg.id
                elif event["type"] == "error":
                    partial = event.get("partial_content", "")
                    await add_message(
                        db,
                        conversation_id=conv.id,
                        role="assistant",
                        content=partial,
                        provider_slug=event.get("provider"),
                        model_id=event.get("model"),
                        status="partial" if partial else "failed",
                        error_message=event["message"],
                    )
                yield f"data: {json.dumps(event)}\n\n"
        except ValueError as exc:
            err_payload = {"type": "error", "error_type": "validation", "message": str(exc)}
            yield f"data: {json.dumps(err_payload)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
