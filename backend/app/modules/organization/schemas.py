from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.organization.models import RecordStatus, RelationshipType
from app.shared.schemas import TimestampedOut


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    legal_name: str | None = Field(default=None, max_length=300)
    base_currency: str | None = Field(default=None, min_length=3, max_length=3)
    timezone: str | None = Field(default=None, max_length=64)
    source_reference: str | None = Field(default=None, max_length=200)


class OrganizationOut(TimestampedOut):
    name: str
    legal_name: str | None
    base_currency: str | None
    timezone: str | None
    status: RecordStatus
    source_reference: str | None


class DepartmentCreate(BaseModel):
    department_code: str = Field(min_length=2, max_length=16)
    department_name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    parent_department_id: uuid.UUID | None = None
    head_agent_role_id: uuid.UUID | None = None
    source_reference: str | None = Field(default=None, max_length=200)


class DepartmentUpdate(BaseModel):
    department_name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    parent_department_id: uuid.UUID | None = None
    head_agent_role_id: uuid.UUID | None = None
    status: RecordStatus | None = None


class DepartmentOut(TimestampedOut):
    organization_id: uuid.UUID
    department_code: str
    department_name: str
    description: str | None
    parent_department_id: uuid.UUID | None
    head_agent_role_id: uuid.UUID | None
    status: RecordStatus
    source_reference: str | None


class PositionCreate(BaseModel):
    department_id: uuid.UUID
    code: str = Field(min_length=2, max_length=16)
    title: str = Field(min_length=1, max_length=200)
    is_department_head: bool = False
    source_reference: str | None = Field(default=None, max_length=200)


class PositionOut(TimestampedOut):
    department_id: uuid.UUID
    code: str
    title: str
    is_department_head: bool
    status: RecordStatus
    source_reference: str | None


class ReportingRelationshipCreate(BaseModel):
    subordinate_role_id: uuid.UUID
    manager_role_id: uuid.UUID | None = None
    manager_label: str | None = Field(default=None, max_length=200)
    relationship_type: RelationshipType = RelationshipType.DIRECT
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    source_reference: str | None = Field(default=None, max_length=200)


class ReportingRelationshipOut(TimestampedOut):
    subordinate_role_id: uuid.UUID
    manager_role_id: uuid.UUID | None
    manager_label: str | None
    relationship_type: RelationshipType
    valid_from: datetime | None
    valid_until: datetime | None
    relationship_type: RelationshipType
    source_reference: str | None


class OrgChartNode(BaseModel):
    code: str
    title: str
    department_code: str
    reports_to: str | None
    relationship_type: str


class OrgChartOut(BaseModel):
    organization: str
    departments: list[dict]
    reporting_lines: list[OrgChartNode]
