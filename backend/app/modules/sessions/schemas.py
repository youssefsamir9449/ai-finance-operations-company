"""Request and response shapes for agent sessions (TIS-001 Part 11.5)."""
from __future__ import annotations

import uuid

from pydantic import BaseModel, Field

from app.shared.schemas import TimestampedOut


class AgentSessionCreate(BaseModel):
    agent_role_id: uuid.UUID
    client_id: uuid.UUID | None = None
    agent_version_id: uuid.UUID | None = None
    agent_instance_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None
    workflow_run_id: uuid.UUID | None = None
    # How many recent turns a run reads back. The default is 20; the value is
    # stored on the session and shown with it.
    context_turn_limit: int = Field(default=20, ge=0, le=200)


class AgentSessionTurnCreate(BaseModel):
    speaker: str = Field(pattern="^(agent|user|system|tool)$")
    content: str = Field(min_length=1)
    # Kept beside the content so it can outlive it: the tool's name, a short
    # outcome, and an error code. All three are sanitized like the content.
    tool_name: str | None = Field(default=None, max_length=100)
    outcome_summary: str | None = Field(default=None, max_length=200)
    error_code: str | None = Field(default=None, max_length=50)


class AgentSessionTurnOut(TimestampedOut):
    session_id: uuid.UUID
    sequence: int
    speaker: str
    content: str
    tool_name: str | None = None
    outcome_summary: str | None = None
    error_code: str | None = None


class AgentSessionOut(TimestampedOut):
    client_id: uuid.UUID | None
    agent_role_id: uuid.UUID
    agent_version_id: uuid.UUID | None
    agent_instance_id: uuid.UUID | None
    task_id: uuid.UUID | None
    workflow_run_id: uuid.UUID | None
    status: str
    turn_count: int
    context_turn_limit: int
    opened_by: uuid.UUID | None
    opened_at: object
    closed_at: object | None
    content_purged_at: object | None = None
    metadata_expires_at: object | None = None


class AgentSessionDetailOut(AgentSessionOut):
    turns: list[AgentSessionTurnOut]
