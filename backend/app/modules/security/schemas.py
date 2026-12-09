"""Schemas for the security controls API."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class ControlUpdate(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class ControlOut(BaseModel):
    code: str
    engaged: bool
    source: str
    reason: str | None = None
    engaged_by: uuid.UUID | None = None
    engaged_at: datetime | None = None
