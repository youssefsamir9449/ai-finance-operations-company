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


class AgentSessionTurnOut(TimestampedOut):
    session_id: uuid.UUID
    sequence: int
    speaker: str
    content: str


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


class AgentSessionDetailOut(AgentSessionOut):
    turns: list[AgentSessionTurnOut]
