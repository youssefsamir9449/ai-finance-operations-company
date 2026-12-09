from __future__ import annotations

import uuid

from pydantic import BaseModel, Field, field_validator

from app.core.risk import effective_risk_level
from app.shared.schemas import TimestampedOut


class PermissionOut(TimestampedOut):
    permission_code: str
    resource: str
    action: str
    # Never null on the way out: a caller that receives null has no way to tell a
    # missing level from a harmless one, and this is the field that gates
    # approvals. An unknown level is reported as the restrictive one.
    risk_level: str = "unclassified"
    description: str | None

    @field_validator("risk_level", mode="before")
    @classmethod
    def _never_permissive_by_default(cls, value: str | None) -> str:
        return effective_risk_level(value)


class RoleCreate(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=500)


class RoleOut(TimestampedOut):
    code: str
    name: str
    description: str | None
    is_system: bool
    permissions: list[PermissionOut] = []


class RolePermissionsSet(BaseModel):
    """Changing a role's permissions is a restricted action (ACOS-001 8.2 D)."""

    permission_codes: list[str]
    approval_request_id: uuid.UUID | None = None


class UserCreate(BaseModel):
    email: str = Field(min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    display_name: str | None = Field(default=None, max_length=200)
    password: str | None = Field(default=None, min_length=12, max_length=256)
    is_founder: bool = False
    tenant_id: uuid.UUID | None = None
    role_codes: list[str] = []


class UserOut(TimestampedOut):
    email: str
    display_name: str | None
    user_type: str
    status: str
    tenant_id: uuid.UUID | None
    roles: list[str] = []


class UserRolesSet(BaseModel):
    role_codes: list[str]
    approval_request_id: uuid.UUID | None = None
