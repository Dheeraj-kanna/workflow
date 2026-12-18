from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.user import User
from app.schemas import FileRenameRequest, FileSaveRequest
from app.services.file_service import (
    create_or_update_file,
    delete_project_file,
    get_project_file,
    list_project_files,
    rename_project_file,
)
from app.services.project_service import get_project_for_user

router = APIRouter(prefix="/projects/{project_id}/files", tags=["files"])


def _serialize_file(f, include_content: bool = False) -> dict:
    data = {
        "id": f.id,
        "project_id": f.project_id,
        "path": f.path,
        "name": f.name,
        "mime_type": f.mime_type,
        "language": f.language,
        "size_bytes": f.size_bytes,
        "version": f.version,
        "updated_at": f.updated_at,
    }
    if include_content:
        data["content"] = f.content or ""
    return data


@router.get("")
async def get_files(
    project_id: str,
    search: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    files = await list_project_files(db, project_id, search=search)
    return {"files": [_serialize_file(f) for f in files]}


@router.get("/{file_id}")
async def get_file(
    project_id: str,
    file_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    f = await get_project_file(db, project_id, file_id)
    if not f:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")
    return {"file": _serialize_file(f, include_content=True)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def save_file(
    project_id: str,
    body: FileSaveRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    try:
        f = await create_or_update_file(
            db, project_id=project_id, user_id=user.id, path=body.path, content=body.content
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"file": _serialize_file(f, include_content=True)}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_file(
    project_id: str,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    settings = get_settings()
    raw = await file.read()
    if len(raw) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Uploaded file exceeds maximum size limit (5MB).",
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only UTF-8 text and source code files are supported in project workspace.",
        ) from exc

    try:
        saved = await create_or_update_file(
            db,
            project_id=project_id,
            user_id=user.id,
            path=file.filename or "uploaded.txt",
            content=text,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"file": _serialize_file(saved, include_content=True)}


@router.patch("/{file_id}/rename")
async def rename_file(
    project_id: str,
    file_id: str,
    body: FileRenameRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    try:
        f = await rename_project_file(
            db, project_id=project_id, file_id=file_id, new_path=body.new_path
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if not f:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")
    return {"file": _serialize_file(f)}


@router.delete("/{file_id}")
async def remove_file(
    project_id: str,
    file_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await get_project_for_user(db, user_id=user.id, project_id=project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    ok = await delete_project_file(db, project_id=project_id, file_id=file_id, user_id=user.id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")
    return {"ok": True}
