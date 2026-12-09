"""Context builder (TIS-001 Part 11.2).

Sends only what the task needs: the identifiers, the required outputs and the
open exception, never the whole client record.
"""
from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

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
        if self.instructions:
            lines.append(self.instructions)
        return "\n".join(lines)

    def as_dict(self) -> dict:
        return asdict(self)


def build_context(db: Session, task_id: uuid.UUID, *, instructions: str | None = None) -> TaskContext:
    task = db.get(Task, task_id)
    if task is None:
        from app.core.exceptions import NotFound

        raise NotFound("task not found")

    required = (task.task_type or "").split(":")[0]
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
    )
