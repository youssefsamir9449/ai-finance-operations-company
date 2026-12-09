"""Task API schemas (TIS-001 Part 6.7, Part 7.1)."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.tasks.models import Priority, TaskStatus
from app.shared.schemas import TimestampedOut


class TaskCreate(BaseModel):
    """TIS-001 Part 7.1 create-task request."""

    client_id: uuid.UUID | None = None
    engagement_id: uuid.UUID | None = None
    task_type: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=300)
    description: str | None = None
    priority: Priority = Priority.P3
    due_at: datetime | None = None
    workflow_code: str | None = Field(default=None, max_length=32)
    input_references: list[uuid.UUID] = Field(default_factory=list)
    supervising_agent_role_id: uuid.UUID | None = None
    idempotency_key: str | None = Field(default=None, max_length=200)


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = None
    priority: Priority | None = None
    due_at: datetime | None = None
    supervising_agent_role_id: uuid.UUID | None = None


class TaskAssign(BaseModel):
    agent_instance_id: uuid.UUID | None = None
    agent_role_id: uuid.UUID | None = None


class TaskOut(TimestampedOut):
    tenant_id: uuid.UUID | None
    client_id: uuid.UUID | None
    engagement_id: uuid.UUID | None
    workflow_run_id: uuid.UUID | None
    task_code: str
    task_type: str
    title: str
    description: str | None
    assigned_agent_instance_id: uuid.UUID | None
    supervising_agent_role_id: uuid.UUID | None
    priority: Priority
    status: TaskStatus
    due_at: datetime | None
    completed_at: datetime | None
    idempotency_key: str | None
    record_version: int
    attempt_count: int
    failure_category: str | None
    failure_reason: str | None


class TaskEventOut(TimestampedOut):
    task_id: uuid.UUID
    event_type: str
    previous_status: str | None
    new_status: str | None
    actor_type: str
    actor_id: str | None
    event_data: dict | None
