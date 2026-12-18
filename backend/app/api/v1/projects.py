from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas import (
    InstructionCreate,
    InstructionUpdate,
    MemoryCreate,
    ProjectCreate,
    ProjectUpdate,
)
from app.services.project_service import (
    create_project,
    create_project_instruction,
    create_project_memory,
    delete_project,
    delete_project_instruction,
    delete_project_memory,
    get_project_for_user,
    list_project_instructions,
    list_project_memories,
    list_user_projects,
    update_project,
    update_project_instruction,
)

router = APIRouter(prefix="/projects", tags=["projects"])


def _serialize_project(p) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "default_provider_slug": p.default_provider_slug,
        "default_model_id": p.default_model_id,
        "created_at": p.created_at,
        "updated_at": p.updated_at,
    }


@router.get("")
async def get_projects(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    projects = await list_user_projects(db, user.id)
    return {"projects": [_serialize_project(p) for p in projects]}


@router.post("", status_code=status.HTTP_201_CREATED)
async def post_project(
    body: ProjectCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await create_project(
        db,
        user_id=user.id,
        name=body.name,
        description=body.description,
        default_provider_slug=body.default_provider_slug,
        default_model_id=body.default_model_id,
    )
    return {"project": _serialize_project(project)}


@router.get("/{project_id}")
async def get_project(
    project_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    return {"project": _serialize_project(project)}


@router.patch("/{project_id}")
async def patch_project(
    project_id: str,
    body: ProjectUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    updated = await update_project(
        db,
        project,
        name=body.name,
        description=body.description,
        default_provider_slug=body.default_provider_slug,
        default_model_id=body.default_model_id,
    )
    return {"project": _serialize_project(updated)}


@router.delete("/{project_id}")
async def remove_project(
    project_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    try:
        await delete_project(db, project, user.id)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return {"ok": True}


# --- Instructions ---

@router.get("/{project_id}/instructions")
async def get_instructions(
    project_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    items = await list_project_instructions(db, project_id)
    return {
        "instructions": [
            {
                "id": i.id,
                "title": i.title,
                "content": i.content,
                "is_active": i.is_active,
                "priority": i.priority,
                "updated_at": i.updated_at,
            }
            for i in items
        ]
    }


@router.post("/{project_id}/instructions", status_code=status.HTTP_201_CREATED)
async def post_instruction(
    project_id: str,
    body: InstructionCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    ins = await create_project_instruction(
        db, project_id=project_id, title=body.title, content=body.content, is_active=body.is_active
    )
    return {
        "instruction": {
            "id": ins.id,
            "title": ins.title,
            "content": ins.content,
            "is_active": ins.is_active,
            "updated_at": ins.updated_at,
        }
    }


@router.patch("/{project_id}/instructions/{instruction_id}")
async def patch_instruction(
    project_id: str,
    instruction_id: str,
    body: InstructionUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    ins = await update_project_instruction(
        db,
        project_id=project_id,
        instruction_id=instruction_id,
        title=body.title,
        content=body.content,
        is_active=body.is_active,
    )
    if not ins:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Instruction not found.")
    return {
        "instruction": {
            "id": ins.id,
            "title": ins.title,
            "content": ins.content,
            "is_active": ins.is_active,
            "updated_at": ins.updated_at,
        }
    }


@router.delete("/{project_id}/instructions/{instruction_id}")
async def remove_instruction(
    project_id: str,
    instruction_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    ok = await delete_project_instruction(db, project_id=project_id, instruction_id=instruction_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Instruction not found.")
    return {"ok": True}


# --- Memory ---

@router.get("/{project_id}/memory")
async def get_memories(
    project_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    items = await list_project_memories(db, project_id)
    return {
        "memories": [
            {
                "id": m.id,
                "memory_type": m.memory_type,
                "title": m.title,
                "content": m.content,
                "source": m.source,
                "is_pinned": m.is_pinned,
                "updated_at": m.updated_at,
            }
            for m in items
        ]
    }


@router.post("/{project_id}/memory", status_code=status.HTTP_201_CREATED)
async def post_memory(
    project_id: str,
    body: MemoryCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    mem = await create_project_memory(
        db,
        project_id=project_id,
        memory_type=body.memory_type,
        title=body.title,
        content=body.content,
        source="user",
        is_pinned=body.is_pinned,
    )
    return {
        "memory": {
            "id": mem.id,
            "memory_type": mem.memory_type,
            "title": mem.title,
            "content": mem.content,
            "source": mem.source,
            "is_pinned": mem.is_pinned,
            "updated_at": mem.updated_at,
        }
    }


@router.delete("/{project_id}/memory/{memory_id}")
async def remove_memory(
    project_id: str,
    memory_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    ok = await delete_project_memory(db, project_id=project_id, memory_id=memory_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory item not found.")
    return {"ok": True}
