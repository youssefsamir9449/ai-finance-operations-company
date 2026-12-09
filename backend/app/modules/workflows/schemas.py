"""Workflow API schemas (TIS-001 Part 6.8)."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.workflows.models import RunStatus, StepStatus, WorkflowStatus
from app.shared.schemas import TimestampedOut


class WorkflowCreate(BaseModel):
    workflow_code: str = Field(min_length=2, max_length=32)
    workflow_name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    owner_agent_role_id: uuid.UUID | None = None


class WorkflowOut(TimestampedOut):
    workflow_code: str
    workflow_name: str
    owner_agent_role_id: uuid.UUID | None
    description: str | None
    status: WorkflowStatus


class WorkflowVersionCreate(BaseModel):
    definition: dict
    input_schema: dict | None = None
    output_schema: dict | None = None


class WorkflowVersionOut(TimestampedOut):
    workflow_definition_id: uuid.UUID
    version_number: int
    definition: dict
    input_schema: dict | None
    output_schema: dict | None
    approved_at: datetime | None


class WorkflowRunCreate(BaseModel):
    workflow_code: str | None = Field(default=None, max_length=32)
    workflow_definition_id: uuid.UUID | None = None
    client_id: uuid.UUID | None = None
    engagement_id: uuid.UUID | None = None
    input_data: dict | None = None


class WorkflowStepOut(TimestampedOut):
    workflow_run_id: uuid.UUID
    step_code: str
    sequence_number: int
    status: StepStatus
    task_id: uuid.UUID | None
    assigned_agent_role_id: uuid.UUID | None
    attempt_count: int
    failure_category: str | None
    failure_reason: str | None
    result: dict | None
    started_at: datetime | None
    completed_at: datetime | None


class WorkflowRunOut(TimestampedOut):
    workflow_version_id: uuid.UUID
    client_id: uuid.UUID | None
    engagement_id: uuid.UUID | None
    status: RunStatus
    started_at: datetime | None
    completed_at: datetime | None
    correlation_id: uuid.UUID
    failure_reason: str | None
    steps: list[WorkflowStepOut] = Field(default_factory=list)
