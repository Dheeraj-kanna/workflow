from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Message
from app.models.project import Project, ProjectFile, ProjectInstruction, ProjectMemory
from app.providers.base import NormalizedMessage


def estimate_tokens(text: str) -> int:
    """Fast deterministic token estimator (~4 chars per token)."""
    if not text:
        return 0
    return max(1, len(text) // 4)


@dataclass
class AssembledContext:
    system_prompt: str
    messages: list[NormalizedMessage]
    estimated_input_tokens: int
    included_instructions_count: int
    included_memories_count: int
    included_files: list[str]
    included_history_count: int
    truncated_history_count: int


async def assemble_project_context(
    db: AsyncSession,
    *,
    project: Project,
    conversation_id: str,
    user_prompt: str,
    target_context_window: int = 128000,
    max_output_tokens: int = 4096,
    attached_file_ids: list[str] | None = None,
) -> AssembledContext:
    """
    Assemble token-budgeted project context for any destination model.
    Keeps user-approved instructions, pinned/relevant memories, relevant files,
    and recent conversation history distinct and within the model's context budget.
    """
    # Reserve space for output + safety margin
    budget_tokens = max(2048, int(target_context_window * 0.75) - max_output_tokens)
    used_tokens = 0

    # 1. Project Identity & User-Approved Instructions
    instr_res = await db.execute(
        select(ProjectInstruction)
        .where(
            ProjectInstruction.project_id == project.id,
            ProjectInstruction.is_active.is_(True),
        )
        .order_by(ProjectInstruction.priority.asc())
    )
    instructions = list(instr_res.scalars().all())

    system_sections: list[str] = [
        f"You are working inside OneSpace AI project: '{project.name}'."
    ]
    if project.description:
        system_sections.append(f"Project Description: {project.description}")

    included_instr = 0
    if instructions:
        instr_texts = []
        for ins in instructions:
            t = f"- [{ins.title}]: {ins.content}"
            cost = estimate_tokens(t)
            if used_tokens + cost < budget_tokens * 0.25:
                instr_texts.append(t)
                used_tokens += cost
                included_instr += 1
        if instr_texts:
            system_sections.append("User-Approved Project Instructions:\n" + "\n".join(instr_texts))

    # 2. Project Memory (Pinned Decisions & Summaries)
    mem_res = await db.execute(
        select(ProjectMemory)
        .where(ProjectMemory.project_id == project.id)
        .order_by(ProjectMemory.is_pinned.desc(), ProjectMemory.updated_at.desc())
        .limit(10)
    )
    memories = list(mem_res.scalars().all())
    included_mem = 0
    if memories:
        mem_texts = []
        for mem in memories:
            t = f"- ({mem.memory_type}, source={mem.source}) {mem.title}: {mem.content}"
            cost = estimate_tokens(t)
            if used_tokens + cost < budget_tokens * 0.40:
                mem_texts.append(t)
                used_tokens += cost
                included_mem += 1
        if mem_texts:
            system_sections.append("Project Decisions & Context Memory:\n" + "\n".join(mem_texts))

    # 3. Relevant Project Files (explicitly attached or keyword-matched)
    file_res = await db.execute(
        select(ProjectFile)
        .where(ProjectFile.project_id == project.id)
        .order_by(ProjectFile.updated_at.desc())
    )
    all_files = list(file_res.scalars().all())
    attached_set = set(attached_file_ids or [])
    query_words = {w.lower() for w in user_prompt.split() if len(w) > 3}

    scored_files: list[tuple[int, ProjectFile]] = []
    for f in all_files:
        score = 0
        if f.id in attached_set:
            score += 100
        if any(w in f.path.lower() for w in query_words):
            score += 20
        if score > 0 or len(all_files) <= 3:
            scored_files.append((score, f))
    scored_files.sort(key=lambda x: x[0], reverse=True)

    included_files: list[str] = []
    file_blocks: list[str] = []
    for _, f in scored_files[:6]:
        if not f.content:
            continue
        snippet = f.content[:6000]
        block = f"File: `{f.path}` ({f.language})\n```{f.language}\n{snippet}\n```"
        cost = estimate_tokens(block)
        if used_tokens + cost < budget_tokens * 0.65:
            file_blocks.append(block)
            included_files.append(f.path)
            used_tokens += cost
    if file_blocks:
        system_sections.append("Relevant Project Files:\n" + "\n\n".join(file_blocks))

    system_prompt = "\n\n".join(system_sections)

    # 4. Conversation History (newest-first fit within remaining budget, then chronological)
    msg_res = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id, Message.status != "failed")
        .order_by(Message.created_at.asc())
    )
    history = list(msg_res.scalars().all())
    user_prompt_tokens = estimate_tokens(user_prompt)
    used_tokens += user_prompt_tokens

    selected_history: list[NormalizedMessage] = []
    truncated_count = 0
    for msg in reversed(history):
        if not msg.content:
            continue
        cost = estimate_tokens(msg.content)
        if used_tokens + cost <= budget_tokens:
            role = msg.role if msg.role in ("user", "assistant", "system") else "user"
            selected_history.append(NormalizedMessage(role=role, content=msg.content))  # type: ignore[arg-type]
            used_tokens += cost
        else:
            truncated_count += 1

    selected_history.reverse()
    selected_history.append(NormalizedMessage(role="user", content=user_prompt))

    return AssembledContext(
        system_prompt=system_prompt,
        messages=selected_history,
        estimated_input_tokens=used_tokens,
        included_instructions_count=included_instr,
        included_memories_count=included_mem,
        included_files=included_files,
        included_history_count=len(selected_history) - 1,
        truncated_history_count=truncated_count,
    )
