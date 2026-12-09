from __future__ import annotations

import uuid

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=1, max_length=256)


class PrincipalOut(BaseModel):
    user_id: uuid.UUID
    email: str
    display_name: str | None = None
    user_type: str
    tenant_id: uuid.UUID | None = None
    corporate_scope: bool
    auth_provider: str
    permissions: list[str]


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    principal: PrincipalOut
