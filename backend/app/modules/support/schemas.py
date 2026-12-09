"""Support ticket payloads."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.support.models import STATUSES


class SupportRequestCreate(BaseModel):
    subject: str = Field(min_length=3, max_length=200)
    body: str = Field(min_length=1)


class SupportRequestUpdate(BaseModel):
    status: str | None = None
    client_note: str | None = None
    internal_note: str | None = None


class SupportRequestOut(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID
    subject: str
    body: str
    status: str
    opened_by: uuid.UUID | None
    opened_by_client_user: bool
    client_note: str | None
    # Populated only for a corporate caller; null for a portal caller.
    internal_note: str | None
    created_at: datetime | None
    updated_at: datetime | None


__all__ = [
    "STATUSES",
    "SupportRequestCreate",
    "SupportRequestOut",
    "SupportRequestUpdate",
]
