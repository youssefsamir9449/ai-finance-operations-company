from __future__ import annotations

import uuid

from pydantic import BaseModel, Field


class AgentVersionCreate(BaseModel):
    version_number: int = Field(ge=1)
    system_prompt: str | None = None
    input_schema: dict | None = None
    output_schema: dict | None = None
    configuration: dict | None = None


from app.core.permissions import ApprovalType
from app.modules.agents.models import AgentStatus
from app.shared.schemas import TimestampedOut


class AgentRoleCreate(BaseModel):
    """Register a logical role. Only stated fields; anything unknown stays null."""

    agent_code: str = Field(min_length=2, max_length=16)
    agent_name: str = Field(min_length=1, max_length=200)
    department_id: uuid.UUID
    job_title: str = Field(min_length=1, max_length=200)
    role_version: str = Field(default="1.0", max_length=32)
    manager_agent_code: str | None = Field(default=None, max_length=32)
    reports_to_label: str | None = Field(default=None, max_length=200)
    coordinates_with: str | None = Field(default=None, max_length=200)
    direct_reports: str | None = None
    mission: str | None = None
    responsibilities: list[str] | None = None
    inputs: list[str] | None = None
    outputs: list[str] | None = None
    tools: list[str] | None = None
    authority: str | None = None
    prohibitions: str | None = None
    restrictions: str | None = None
    escalation: str | None = None
    kpis: list[str] | None = None
    priority: str | None = Field(default=None, max_length=64)
    functional_independence: str | None = None
    independent_oversight: str | None = None
    source_document: str | None = Field(default=None, max_length=200)
    source_section: str | None = Field(default=None, max_length=200)


class AgentRoleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    job_title: str | None = Field(default=None, min_length=1, max_length=200)
    department_id: uuid.UUID | None = None
    role_version: str | None = Field(default=None, max_length=32)
    manager_agent_code: str | None = Field(default=None, max_length=32)
    mission: str | None = None
    responsibilities: list[str] | None = None
    inputs: list[str] | None = None
    outputs: list[str] | None = None
    tools: list[str] | None = None
    authority: str | None = None
    prohibitions: str | None = None
    escalation: str | None = None
    kpis: list[str] | None = None
    priority: str | None = None


class AgentStatusChange(BaseModel):
    status: AgentStatus
    reason: str | None = Field(default=None, max_length=500)
    approval_request_id: uuid.UUID | None = None


class AgentRoleOut(TimestampedOut):
    agent_code: str
    agent_name: str
    department_id: uuid.UUID
    job_title: str
    role_version: str
    status: AgentStatus
    manager_agent_code: str | None
    reports_to_label: str | None
    manager_role_id: uuid.UUID | None
    coordinates_with: str | None
    direct_reports: str | None
    mission: str | None
    responsibilities: list | None
    inputs: list | None
    outputs: list | None
    tools: list | None
    authority: str | None
    prohibitions: str | None
    restrictions: str | None
    escalation: str | None
    kpis: list | None
    priority: str | None
    functional_independence: str | None
    independent_oversight: str | None
    source_document: str | None
    source_section: str | None


class AgentInstanceCreate(BaseModel):
    agent_role_id: uuid.UUID
    name: str = Field(min_length=1, max_length=200)
    tenant_id: uuid.UUID | None = None
    agent_version_id: uuid.UUID | None = None


class AgentInstanceOut(TimestampedOut):
    agent_role_id: uuid.UUID
    agent_version_id: uuid.UUID | None
    tenant_id: uuid.UUID | None
    name: str
    status: AgentStatus
    # The runner uses the instance whose name is derived from the role and the
    # tenant, and no other. False means this record will never host a run.
    used_by_runtime: bool


class AgentPermissionItem(BaseModel):
    permission_code: str = Field(min_length=3, max_length=120)
    client_scope: uuid.UUID | None = None
    data_classification: str | None = Field(default=None, max_length=64)
    requires_approval: bool = False
    approval_type: ApprovalType | None = None


class AgentPermissionSet(BaseModel):
    """Replacing an agent's permissions is a restricted action (ACOS-001 8.2 D)."""

    permissions: list[AgentPermissionItem]
    approval_request_id: uuid.UUID | None = None


class AgentPermissionOut(TimestampedOut):
    agent_role_id: uuid.UUID
    permission_code: str
    client_scope: uuid.UUID | None
    engagement_scope: uuid.UUID | None
    data_classification: str | None
    requires_approval: bool
    approval_type: ApprovalType | None
    approval_request_id: uuid.UUID | None
