"""Context builder (TIS-001 Part 11.2).

Sends only what the task needs: the identifiers, the required outputs and the
open exception, never the whole client record.
"""
from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.sessions.models import AgentSession, AgentSessionTurn
from app.modules.tasks.models import Task


@dataclass
class TaskContext:
    task_id: str
    task_code: str
    task_type: str
    title: str
    client_id: str | None
    engagement_id: str | None
    workflow_step: str | None
    required_outputs: list[str] = field(default_factory=list)
    document_references: list[str] = field(default_factory=list)
    exceptions: list[dict] = field(default_factory=list)
    policies: list[str] = field(default_factory=list)
    instructions: str | None = None
    # The session's earlier turns, oldest first, already cut to the session's
    # own limit. ``conversation_total`` is how many turns the session holds, so a
    # truncated read says so instead of looking like the whole conversation.
    conversation: list[dict] = field(default_factory=list)
    conversation_total: int = 0
    conversation_limit: int = 0

    def as_prompt(self) -> str:
        lines = [
            f"Task {self.task_code}: {self.title}",
            f"Type: {self.task_type}",
        ]
        if self.client_id:
            lines.append(f"Client: {self.client_id}")
        if self.engagement_id:
            lines.append(f"Engagement: {self.engagement_id}")
        if self.workflow_step:
            lines.append(f"Workflow step: {self.workflow_step}")
        if self.required_outputs:
            lines.append("Required outputs: " + ", ".join(self.required_outputs))
        if self.document_references:
            lines.append("Documents: " + ", ".join(self.document_references))
        if self.policies:
            lines.append("Policies: " + "; ".join(self.policies))
        if self.exceptions:
            lines.append(f"Open exceptions: {len(self.exceptions)}")
        if self.conversation:
            shown = len(self.conversation)
            if self.conversation_total > shown:
                lines.append(
                    f"Conversation so far (last {shown} of {self.conversation_total} turns; "
                    f"the session keeps {self.conversation_limit} in context):"
                )
            else:
                lines.append("Conversation so far:")
            for turn in self.conversation:
                lines.append(f"  {turn['speaker']}: {turn['content']}")
        if self.instructions:
            lines.append(self.instructions)
        return "\n".join(lines)

    def as_dict(self) -> dict:
        return asdict(self)


def load_session_turns(db: Session, session: AgentSession) -> tuple[list[dict], int]:
    """The turns a run may read, oldest first, cut to the session's own limit.

    The limit lives on the session, so what the runtime was allowed to read is a
    fact on the record. Nothing is deleted: a turn outside the window is still
    stored, it is simply not carried into this run.
    """
    total = db.execute(
        select(func.count()).select_from(AgentSessionTurn).where(
            AgentSessionTurn.session_id == session.id
        )
    ).scalar_one()
    if session.context_turn_limit <= 0 or total == 0:
        return [], int(total)
    rows = db.execute(
        select(AgentSessionTurn)
        .where(AgentSessionTurn.session_id == session.id)
        .order_by(AgentSessionTurn.sequence.desc())
        .limit(session.context_turn_limit)
    ).scalars()
    ordered = list(reversed(list(rows)))
    return (
        [{"sequence": turn.sequence, "speaker": turn.speaker, "content": turn.content} for turn in ordered],
        int(total),
    )


def build_context(
    db: Session,
    task_id: uuid.UUID,
    *,
    instructions: str | None = None,
    session: AgentSession | None = None,
) -> TaskContext:
    task = db.get(Task, task_id)
    if task is None:
        from app.core.exceptions import NotFound

        raise NotFound("task not found")

    required = (task.task_type or "").split(":")[0]
    conversation: list[dict] = []
    conversation_total = 0
    conversation_limit = 0
    if session is not None:
        conversation, conversation_total = load_session_turns(db, session)
        conversation_limit = session.context_turn_limit
    return TaskContext(
        task_id=str(task.id),
        task_code=task.task_code,
        task_type=task.task_type,
        title=task.title,
        client_id=str(task.client_id) if task.client_id else None,
        engagement_id=str(task.engagement_id) if task.engagement_id else None,
        workflow_step=task.scope_type,
        required_outputs=[required] if required else [],
        instructions=instructions,
        conversation=conversation,
        conversation_total=conversation_total,
        conversation_limit=conversation_limit,
    )
