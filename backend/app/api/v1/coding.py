from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.providers.base import ProviderError
from app.schemas import CodeProposalRequest, CodeProposalResolveRequest
from app.services.coding_service import (
    generate_code_proposal,
    list_proposals,
    resolve_proposal,
)
from app.services.project_service import get_project_for_user

router = APIRouter(prefix="/projects/{project_id}/coding", tags=["coding"])


def _serialize_proposal(p) -> dict:
    return {
        "id": p.id,
        "project_id": p.project_id,
        "file_id": p.file_id,
        "file_path": p.file_path,
        "original_content": p.original_content,
        "proposed_content": p.proposed_content,
        "diff_text": p.diff_text,
        "explanation": p.explanation,
        "provider_slug": p.provider_slug,
        "model_id": p.model_id,
        "status": p.status,
        "created_at": p.created_at,
        "resolved_at": p.resolved_at,
    }


@router.get("/proposals")
async def get_proposals(
    project_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    items = await list_proposals(db, project_id=project_id, user_id=user.id)
    return {"proposals": [_serialize_proposal(p) for p in items]}


@router.post("/proposals", status_code=status.HTTP_201_CREATED)
async def create_proposal(
    project_id: str,
    body: CodeProposalRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    try:
        p = await generate_code_proposal(
            db,
            user_id=user.id,
            project=project,
            file_path=body.file_path,
            original_content=body.original_content,
            instruction=body.instruction,
            provider_slug=body.provider_slug,
            model_id=body.model_id,
            file_id=body.file_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=exc.message) from exc
    return {"proposal": _serialize_proposal(p)}


@router.post("/proposals/{proposal_id}/resolve")
async def resolve(
    project_id: str,
    proposal_id: str,
    body: CodeProposalResolveRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    try:
        p = await resolve_proposal(
            db,
            user_id=user.id,
            project_id=project_id,
            proposal_id=proposal_id,
            accept=body.accept,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"proposal": _serialize_proposal(p)}
