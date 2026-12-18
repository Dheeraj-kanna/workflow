import difflib
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt_secret
from app.models.project import FileModificationProposal, Project
from app.providers.base import GenerationRequest, NormalizedMessage
from app.providers.registry import provider_registry
from app.services.audit_service import log_activity
from app.services.file_service import create_or_update_file, sanitize_project_path
from app.services.provider_service import get_user_connection_by_provider
from app.services.usage_service import record_usage


def compute_unified_diff(path: str, original: str, proposed: str) -> str:
    orig_lines = original.splitlines(keepends=True)
    prop_lines = proposed.splitlines(keepends=True)
    diff = difflib.unified_diff(
        orig_lines,
        prop_lines,
        fromfile=f"a/{path}",
        tofile=f"b/{path}",
        lineterm="",
    )
    return "\n".join(line.rstrip("\n") for line in diff)


async def generate_code_proposal(
    db: AsyncSession,
    *,
    user_id: str,
    project: Project,
    file_path: str,
    original_content: str,
    instruction: str,
    provider_slug: str,
    model_id: str,
    file_id: str | None = None,
) -> FileModificationProposal:
    """Ask the selected AI model to propose a file modification and store a diff for review."""
    safe_path = sanitize_project_path(file_path)
    conn = await get_user_connection_by_provider(db, user_id, provider_slug)
    if not conn or conn.status == "invalid":
        raise ValueError(f"Connected valid API key required for '{provider_slug}'.")

    api_key = decrypt_secret(conn.encrypted_credentials)
    adapter = provider_registry.get(provider_slug)

    system_prompt = (
        f"You are an expert software engineer working in OneSpace AI project '{project.name}'. "
        "Return ONLY the complete updated file content without markdown code fences or extra prose."
    )
    user_msg = (
        f"File: {safe_path}\n"
        f"Instruction: {instruction}\n\n"
        f"Current Content:\n{original_content}"
    )

    resp = await adapter.generate(
        api_key,
        GenerationRequest(
            model_id=model_id,
            system_prompt=system_prompt,
            messages=[NormalizedMessage(role="user", content=user_msg)],
            temperature=0.2,
            max_tokens=4096,
        ),
    )

    proposed_content = resp.content.strip()
    # Strip accidental markdown fences if a model included them
    if proposed_content.startswith("```"):
        lines = proposed_content.splitlines()
        if len(lines) >= 2 and lines[-1].strip() == "```":
            proposed_content = "\n".join(lines[1:-1])

    diff_text = compute_unified_diff(safe_path, original_content, proposed_content)

    await record_usage(
        db,
        user_id=user_id,
        provider_slug=provider_slug,
        model_id=model_id,
        project_id=project.id,
        input_tokens=resp.input_tokens,
        output_tokens=resp.output_tokens,
        usage_source=resp.usage_source,
        status="success",
    )

    proposal = FileModificationProposal(
        project_id=project.id,
        file_id=file_id,
        user_id=user_id,
        file_path=safe_path,
        original_content=original_content,
        proposed_content=proposed_content,
        diff_text=diff_text,
        explanation=instruction,
        provider_slug=provider_slug,
        model_id=model_id,
        status="pending",
    )
    db.add(proposal)
    await db.commit()
    await db.refresh(proposal)
    return proposal


async def resolve_proposal(
    db: AsyncSession,
    *,
    user_id: str,
    project_id: str,
    proposal_id: str,
    accept: bool,
) -> FileModificationProposal:
    res = await db.execute(
        select(FileModificationProposal).where(
            FileModificationProposal.id == proposal_id,
            FileModificationProposal.project_id == project_id,
            FileModificationProposal.user_id == user_id,
        )
    )
    proposal = res.scalar_one_or_none()
    if not proposal:
        raise ValueError("Modification proposal not found.")
    if proposal.status != "pending":
        raise ValueError(f"Proposal already {proposal.status}.")

    proposal.status = "accepted" if accept else "rejected"
    proposal.resolved_at = datetime.now(UTC)

    if accept:
        await create_or_update_file(
            db,
            project_id=project_id,
            user_id=user_id,
            path=proposal.file_path,
            content=proposal.proposed_content,
        )

    await log_activity(
        db,
        user_id=user_id,
        project_id=project_id,
        action=f"coding.proposal_{proposal.status}",
        resource_type="file_modification_proposal",
        resource_id=proposal.id,
        details={"file_path": proposal.file_path},
    )
    await db.commit()
    await db.refresh(proposal)
    return proposal


async def list_proposals(
    db: AsyncSession, *, project_id: str, user_id: str
) -> list[FileModificationProposal]:
    res = await db.execute(
        select(FileModificationProposal)
        .where(
            FileModificationProposal.project_id == project_id,
            FileModificationProposal.user_id == user_id,
        )
        .order_by(FileModificationProposal.created_at.desc())
        .limit(50)
    )
    return list(res.scalars().all())
