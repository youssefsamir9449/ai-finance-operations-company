"""Password hashing and JWT bearer tokens.

Password hashing uses bcrypt directly (no passlib wrapper) so the algorithm can
be replaced by adding a new verifier without touching call sites.
"""
from __future__ import annotations

import datetime as dt
import uuid
from typing import Any

import bcrypt
import jwt

from app.core.config import settings

# Not stated in the blueprint; a defensive floor rather than a business rule.
MIN_PASSWORD_LENGTH = 12


class TokenError(Exception):
    """Raised when a bearer token cannot be trusted."""


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    *,
    subject: uuid.UUID | str,
    email: str,
    tenant_id: uuid.UUID | str | None,
    corporate_scope: bool,
    is_founder: bool,
    ttl_minutes: int | None = None,
    token_id: str | None = None,
) -> str:
    now = dt.datetime.now(dt.timezone.utc)
    expires = now + dt.timedelta(minutes=ttl_minutes or settings.access_token_ttl_minutes)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "email": email,
        "tenant_id": str(tenant_id) if tenant_id else None,
        "corporate_scope": bool(corporate_scope),
        "is_founder": bool(is_founder),
        "jti": token_id or uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int(expires.timestamp()),
        "iss": "ai-cos",
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError as exc:  # pragma: no cover - exercised via API tests
        raise TokenError(str(exc)) from exc
