import mimetypes
from pathlib import PurePosixPath

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.project import ProjectFile
from app.services.audit_service import log_activity

ALLOWED_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".json", ".md", ".txt", ".yaml", ".yml",
    ".toml", ".sql", ".html", ".css", ".scss", ".sh", ".env.example", ".csv",
    ".go", ".rs", ".java", ".c", ".cpp", ".h", ".xml",
}

LANGUAGE_MAP = {
    ".py": "python",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".js": "javascript",
    ".jsx": "javascript",
    ".json": "json",
    ".md": "markdown",
    ".sql": "sql",
    ".html": "html",
    ".css": "css",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".sh": "shell",
    ".go": "go",
    ".rs": "rust",
}


def sanitize_project_path(raw_path: str) -> str:
    """Normalize and validate a relative project file path to prevent path traversal."""
    cleaned = raw_path.strip().replace("\\", "/").lstrip("/")
    if not cleaned or cleaned.startswith(".") and ".." in cleaned:
        raise ValueError("Invalid file path.")
    pure = PurePosixPath(cleaned)
    if ".." in pure.parts or pure.is_absolute():
        raise ValueError("Path traversal is not permitted.")
    normalized = "/".join(p for p in pure.parts if p not in ("", "."))
    if not normalized:
        raise ValueError("Invalid file path.")
    return normalized


def detect_language(path: str) -> str:
    suffix = PurePosixPath(path).suffix.lower()
    return LANGUAGE_MAP.get(suffix, "plaintext")


def validate_file_extension(path: str) -> None:
    suffix = PurePosixPath(path).suffix.lower()
    if suffix and suffix not in ALLOWED_EXTENSIONS:
        raise ValueError(f"File extension '{suffix}' is not permitted.")


async def list_project_files(
    db: AsyncSession, project_id: str, search: str | None = None
) -> list[ProjectFile]:
    stmt = select(ProjectFile).where(ProjectFile.project_id == project_id)
    if search:
        stmt = stmt.where(ProjectFile.path.ilike(f"%{search.strip()}%"))
    stmt = stmt.order_by(ProjectFile.path.asc())
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def get_project_file(
    db: AsyncSession, project_id: str, file_id: str
) -> ProjectFile | None:
    res = await db.execute(
        select(ProjectFile).where(
            ProjectFile.id == file_id, ProjectFile.project_id == project_id
        )
    )
    return res.scalar_one_or_none()


async def create_or_update_file(
    db: AsyncSession,
    *,
    project_id: str,
    user_id: str,
    path: str,
    content: str,
) -> ProjectFile:
    settings = get_settings()
    safe_path = sanitize_project_path(path)
    validate_file_extension(safe_path)

    content_bytes = content.encode("utf-8")
    if len(content_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise ValueError("File exceeds maximum allowed size.")

    res = await db.execute(
        select(ProjectFile).where(
            ProjectFile.project_id == project_id, ProjectFile.path == safe_path
        )
    )
    existing = res.scalar_one_or_none()
    name = PurePosixPath(safe_path).name
    mime_type = mimetypes.guess_type(safe_path)[0] or "text/plain"
    lang = detect_language(safe_path)

    if existing:
        existing.content = content
        existing.size_bytes = len(content_bytes)
        existing.version += 1
        existing.language = lang
        existing.mime_type = mime_type
        f = existing
    else:
        f = ProjectFile(
            project_id=project_id,
            user_id=user_id,
            path=safe_path,
            name=name,
            mime_type=mime_type,
            language=lang,
            content=content,
            size_bytes=len(content_bytes),
        )
        db.add(f)

    await db.flush()
    await log_activity(
        db,
        user_id=user_id,
        project_id=project_id,
        action="file.saved",
        resource_type="project_file",
        resource_id=f.id,
        details={"path": safe_path, "size_bytes": len(content_bytes)},
    )
    await db.commit()
    await db.refresh(f)
    return f


async def rename_project_file(
    db: AsyncSession, *, project_id: str, file_id: str, new_path: str
) -> ProjectFile | None:
    f = await get_project_file(db, project_id, file_id)
    if not f:
        return None
    safe_path = sanitize_project_path(new_path)
    validate_file_extension(safe_path)
    f.path = safe_path
    f.name = PurePosixPath(safe_path).name
    f.language = detect_language(safe_path)
    await db.commit()
    await db.refresh(f)
    return f


async def delete_project_file(
    db: AsyncSession, *, project_id: str, file_id: str, user_id: str
) -> bool:
    f = await get_project_file(db, project_id, file_id)
    if not f:
        return False
    await log_activity(
        db,
        user_id=user_id,
        project_id=project_id,
        action="file.deleted",
        resource_type="project_file",
        resource_id=file_id,
        details={"path": f.path},
    )
    await db.delete(f)
    await db.commit()
    return True
