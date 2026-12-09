"""Identity provider seam.

ACOS-001 Part 3.1 lists "OIDC-compatible identity provider" as the
authentication technology. Phase 1 ships two implementations behind one
interface so the application never depends on how a caller proved who they are:

* ``LocalPasswordProvider`` - password + JWT issued by this service. Used until
  an OIDC provider is provisioned.
* ``OIDCProvider`` - bearer token issued by an external OIDC provider, verified
  here against its JWKS, issuer and audience.

Swapping providers is a configuration change (``AUTH_PROVIDER``), not a code
change in the routers.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Protocol

import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import Unauthorized
from app.core.security import TokenError, decode_access_token, verify_password
from app.modules.identity.models import User, UserStatus


@dataclass(frozen=True)
class Principal:
    """The authenticated caller. Built server-side, never from request bodies."""

    user_id: uuid.UUID
    email: str
    is_founder: bool
    tenant_id: uuid.UUID | None
    corporate_scope: bool
    permissions: frozenset[str] = field(default_factory=frozenset)
    auth_provider: str = "local"
    full_name: str | None = None

    def has(self, permission_code: str) -> bool:
        return permission_code in self.permissions


def load_permissions(session: Session, user_id: uuid.UUID) -> frozenset[str]:
    """Effective permissions, read from the database on every request.

    Reading per request means a revoked grant takes effect immediately instead
    of surviving inside an issued token (ACOS-001 Part 15.2).
    """
    from app.modules.identity.models import Permission, RolePermission, UserRole

    rows = session.execute(
        select(Permission.permission_code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(UserRole, UserRole.role_id == RolePermission.role_id)
        .where(UserRole.user_id == user_id)
    ).scalars()
    return frozenset(rows)


def build_principal(session: Session, user: User, provider: str) -> Principal:
    if user.status is not UserStatus.ACTIVE:
        raise Unauthorized("user is not active")
    permissions = load_permissions(session, user.id)
    return Principal(
        user_id=user.id,
        email=user.email,
        is_founder=user.is_founder,
        tenant_id=user.tenant_id,
        # A founder operates the corporate tenant. Client users are pinned to
        # their own tenant and never get corporate scope.
        corporate_scope=bool(user.is_founder),
        permissions=permissions,
        auth_provider=provider,
        full_name=user.display_name,
    )


class IdentityProvider(Protocol):
    name: str

    def principal_from_token(self, session: Session, token: str) -> Principal: ...


class LocalPasswordProvider:
    name = "local"

    def authenticate(self, session: Session, email: str, password: str) -> User:
        user = session.execute(select(User).where(User.email == email.lower())).scalar_one_or_none()
        if user is None or not verify_password(password, user.password_hash):
            # Same message for unknown user and bad password.
            raise Unauthorized("invalid credentials")
        return user

    def principal_from_token(self, session: Session, token: str) -> Principal:
        try:
            claims = decode_access_token(token)
        except TokenError as exc:
            raise Unauthorized("invalid or expired token") from exc
        try:
            user_id = uuid.UUID(str(claims.get("sub")))
        except (TypeError, ValueError) as exc:
            raise Unauthorized("token subject is not a user id") from exc
        user = session.get(User, user_id)
        if user is None:
            raise Unauthorized("user no longer exists")
        return build_principal(session, user, self.name)


class OIDCProvider:
    """Verifies tokens issued by an external OIDC provider.

    ``key_resolver`` lets tests supply signing keys instead of fetching a JWKS
    document; production uses ``oidc_jwks_url``.
    """

    name = "oidc"

    def __init__(self, key_resolver=None, algorithms: list[str] | None = None) -> None:
        self._algorithms = algorithms or [
            algorithm.strip() for algorithm in settings.oidc_algorithms.split(",") if algorithm.strip()
        ]
        if key_resolver is not None:
            self._resolve = key_resolver
        else:
            if not settings.oidc_jwks_url:
                raise RuntimeError("OIDC_JWKS_URL is required when AUTH_PROVIDER=oidc")
            client = jwt.PyJWKClient(settings.oidc_jwks_url)
            self._resolve = lambda token: client.get_signing_key_from_jwt(token).key

    def decode(self, token: str) -> dict:
        try:
            key = self._resolve(token)
            return jwt.decode(
                token,
                key,
                algorithms=self._algorithms,
                audience=settings.oidc_audience or None,
                issuer=settings.oidc_issuer or None,
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError as exc:
            raise Unauthorized("invalid OIDC token") from exc

    def principal_from_token(self, session: Session, token: str) -> Principal:
        claims = self.decode(token)
        subject = str(claims.get("sub", ""))
        user = session.execute(
            select(User).where(User.external_subject == subject)
        ).scalar_one_or_none()
        if user is None and claims.get("email"):
            user = session.execute(
                select(User).where(User.email == str(claims["email"]).lower())
            ).scalar_one_or_none()
        if user is None:
            raise Unauthorized("no local user is linked to this OIDC subject")
        return build_principal(session, user, self.name)


def get_identity_provider() -> IdentityProvider:
    if settings.auth_provider == "oidc":
        return OIDCProvider()
    return LocalPasswordProvider()
