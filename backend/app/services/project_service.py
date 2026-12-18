from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import (
    Project,
    ProjectInstruction,
    ProjectMembership,
    ProjectMemory,
)
from app.services.audit_service import log_activity


async def create_project(
    db: AsyncSession,
    *,
    user_id: str,
    name: str,
    description: str = "",
    default_provider_slug: str | None = None,
    default_model_id: str | None = None,
) -> Project:
    project = Project(
        owner_id=user_id,
        name=name.strip(),
        description=description.strip(),
        default_provider_slug=default_provider_slug,
        default_model_id=default_model_id,
    )
    db.add(project)
    await db.flush()
    db.add(ProjectMembership(project_id=project.id, user_id=user_id, role="owner"))
    await log_activity(
        db,
        user_id=user_id,
        project_id=project.id,
        action="project.created",
        resource_type="project",
        resource_id=project.id,
        details={"name": project.name},
    )
    await db.commit()
    await db.refresh(project)
    return project


async def list_user_projects(db: AsyncSession, user_id: str) -> list[Project]:
    stmt = (
        select(Project)
        .join(ProjectMembership, Project.id == ProjectMembership.project_id)
        .where(ProjectMembership.user_id == user_id, Project.is_archived.is_(False))
        .order_by(Project.updated_at.desc())
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def get_project_for_user(
    db: AsyncSession, *, user_id: str, project_id: str
) -> Project | None:
    stmt = (
        select(Project)
        .join(ProjectMembership, Project.id == ProjectMembership.project_id)
        .where(Project.id == project_id, ProjectMembership.user_id == user_id)
    )
    res = await db.execute(stmt)
    return res.scalar_one_or_none()


async def update_project(
    db: AsyncSession,
    project: Project,
    *,
    name: str | None = None,
    description: str | None = None,
    default_provider_slug: str | None = None,
    default_model_id: str | None = None,
) -> Project:
    if name is not None and name.strip():
        project.name = name.strip()
    if description is not None:
        project.description = description.strip()
    if default_provider_slug is not None:
        project.default_provider_slug = default_provider_slug or None
    if default_model_id is not None:
        project.default_model_id = default_model_id or None
    await db.commit()
    await db.refresh(project)
    return project


async def delete_project(db: AsyncSession, project: Project, user_id: str) -> None:
    if project.owner_id != user_id:
        raise PermissionError("Only the project owner can delete a project.")
    await db.delete(project)
    await db.commit()


# --- Project Instructions ---

async def list_project_instructions(
    db: AsyncSession, project_id: str
) -> list[ProjectInstruction]:
    stmt = (
        select(ProjectInstruction)
        .where(ProjectInstruction.project_id == project_id)
        .order_by(ProjectInstruction.priority.asc(), ProjectInstruction.created_at.asc())
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def create_project_instruction(
    db: AsyncSession, *, project_id: str, title: str, content: str, is_active: bool = True
) -> ProjectInstruction:
    instr = ProjectInstruction(
        project_id=project_id,
        title=title.strip() or "Project Instruction",
        content=content.strip(),
        is_active=is_active,
    )
    db.add(instr)
    await db.commit()
    await db.refresh(instr)
    return instr


async def update_project_instruction(
    db: AsyncSession,
    *,
    project_id: str,
    instruction_id: str,
    title: str | None = None,
    content: str | None = None,
    is_active: bool | None = None,
) -> ProjectInstruction | None:
    res = await db.execute(
        select(ProjectInstruction).where(
            ProjectInstruction.id == instruction_id,
            ProjectInstruction.project_id == project_id,
        )
    )
    instr = res.scalar_one_or_none()
    if not instr:
        return None
    if title is not None:
        instr.title = title.strip()
    if content is not None:
        instr.content = content.strip()
    if is_active is not None:
        instr.is_active = is_active
    await db.commit()
    await db.refresh(instr)
    return instr


async def delete_project_instruction(
    db: AsyncSession, *, project_id: str, instruction_id: str
) -> bool:
    res = await db.execute(
        select(ProjectInstruction).where(
            ProjectInstruction.id == instruction_id,
            ProjectInstruction.project_id == project_id,
        )
    )
    instr = res.scalar_one_or_none()
    if not instr:
        return False
    await db.delete(instr)
    await db.commit()
    return True


# --- Project Memory (Decisions, Architecture Notes, Summaries) ---

async def list_project_memories(db: AsyncSession, project_id: str) -> list[ProjectMemory]:
    stmt = (
        select(ProjectMemory)
        .where(ProjectMemory.project_id == project_id)
        .order_by(ProjectMemory.is_pinned.desc(), ProjectMemory.updated_at.desc())
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def create_project_memory(
    db: AsyncSession,
    *,
    project_id: str,
    memory_type: str,
    title: str,
    content: str,
    source: str = "user",
    is_pinned: bool = False,
) -> ProjectMemory:
    mem = ProjectMemory(
        project_id=project_id,
        memory_type=memory_type,
        title=title.strip(),
        content=content.strip(),
        source=source,
        is_pinned=is_pinned,
    )
    db.add(mem)
    await db.commit()
    await db.refresh(mem)
    return mem


async def delete_project_memory(
    db: AsyncSession, *, project_id: str, memory_id: str
) -> bool:
    res = await db.execute(
        select(ProjectMemory).where(
            ProjectMemory.id == memory_id,
            ProjectMemory.project_id == project_id,
        )
    )
    mem = res.scalar_one_or_none()
    if not mem:
        return False
    await db.delete(mem)
    await db.commit()
    return True
