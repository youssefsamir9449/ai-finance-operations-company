"""Shared schema helpers."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class IdOut(ORMModel):
    id: uuid.UUID


class TimestampedOut(IdOut):
    created_at: datetime
    updated_at: datetime
