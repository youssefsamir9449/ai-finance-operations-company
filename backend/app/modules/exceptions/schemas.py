"""Request and response bodies for the exception API (TIS-001 Part 6.11).

DBI-001 Part 13 fixes the columns of ``ops.exceptions`` but no document states
the vocabulary for ``status``, ``severity`` or ``category``. Nothing here
invents one: a field the caller does not send stays NULL, and the operational
endpoints (assign, resolve, escalate) apply only the fields they are given.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class ExceptionCreate(BaseModel):
    exception_code: str | None = Field(default=None, max_length=100)
    category: str | None = Field(default=None, max_length=50)
    severity: str | None = Field(default=None, max_length=10)
    description: str | None = None
    financial_impact: Decimal | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    scope_type: str | None = Field(default=None, max_length=20)
    client_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None
    assigned_agent_role_id: uuid.UUID | None = None
    status: str | None = Field(default=None, max_length=30)


class ExceptionOut(BaseModel):
    id: uuid.UUID
    scope_type: str | None
    client_id: uuid.UUID | None
    task_id: uuid.UUID | None
    exception_code: str | None
    category: str | None
    severity: str | None
    description: str | None
    financial_impact: Decimal | None
    currency: str | None
    assigned_agent_role_id: uuid.UUID | None
    status: str | None
    resolution: str | None
    resolved_at: datetime | None

    model_config = {"from_attributes": True}


class ExceptionAssign(BaseModel):
    assigned_agent_role_id: uuid.UUID


class ExceptionResolve(BaseModel):
    resolution: str = Field(min_length=1, max_length=4000)
    status: str | None = Field(default=None, max_length=30)


class ExceptionEscalate(BaseModel):
    severity: str | None = Field(default=None, max_length=10)
    status: str | None = Field(default=None, max_length=30)
    reason: str | None = Field(default=None, max_length=2000)
