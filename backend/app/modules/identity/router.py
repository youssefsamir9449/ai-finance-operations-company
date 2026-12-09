"""Identity APIs (ACOS-001 Part 11.1: authentication, session authorization,
user permissions, agent identity)."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_principal, require, token_id_of
from app.core.config import settings
from app.core.exceptions import Forbidden, NotFound, Unauthorized
from app.modules.audit import service as audit
from app.modules.identity.provider import Principal, LocalPasswordProvider, build_principal
from app.core.security import create_access_token
from app.core.database import apply_scope, get_db
from app.modules.identity.models import User, UserSession
from app.modules.identity.schemas import LoginRequest, PrincipalOut, TokenOut

router = APIRouter(prefix="/auth", tags=["identity"])


def _issue(db: Session, email: str, password: str, request: Request | None = None) -> TokenOut:
    if settings.auth_provider != "local":
        raise Forbidden("password authentication is disabled; present an OIDC bearer token")
    provider = LocalPasswordProvider()
    try:
        user = provider.authenticate(db, email, password)
    except Unauthorized:
        # The failed attempt is a security event (TIS-001 Part 14.5); the request
        # transaction rolls back, so it is written on its own.
        audit.record_security_event(
            event_type="auth.login.failed",
            summary=f"failed login for {email}",
            payload={"email": email},
        )
        raise
    if user.status.value != "active":
        audit.record_security_event(
            event_type="auth.login.failed",
            summary=f"inactive user login attempt: {email}",
            payload={"email": email, "status": user.status.value},
        )
        raise Unauthorized("user is not active")
    principal = build_principal(db, user, provider.name)
    user.last_login_at = datetime.now(timezone.utc)
    db.flush()
    # The tenant is known now, so the session row can be written under it: the
    # row level security policy on ``user_sessions`` needs a scope to insert.
    apply_scope(db, principal.tenant_id, principal.corporate_scope)
    token_id = uuid.uuid4().hex
    token = create_access_token(
        subject=user.id,
        email=user.email,
        tenant_id=user.tenant_id,
        corporate_scope=principal.corporate_scope,
        is_founder=user.is_founder,
        token_id=token_id,
    )
    db.add(
        UserSession(
            user_id=user.id,
            tenant_id=user.tenant_id,
            token_id=token_id,
            expires_at=datetime.now(timezone.utc)
            + timedelta(minutes=settings.access_token_ttl_minutes),
            ip_address=request.client.host if request and request.client else None,
            user_agent=(request.headers.get("user-agent") if request else None),
        )
    )
    db.flush()
    audit.record(
        db,
        event_type="auth.login.succeeded",
        entity_type="user",
        entity_id=user.id,
        tenant_id=user.tenant_id,
        actor_user_id=user.id,
        summary=f"login: {user.email}",
        payload={"provider": provider.name},
    )
    return TokenOut(
        access_token=token,
        expires_in=settings.access_token_ttl_minutes * 60,
        principal=_principal_out(principal),
    )


def _principal_out(principal: Principal) -> PrincipalOut:
    return PrincipalOut(
        user_id=principal.user_id,
        email=principal.email,
        display_name=principal.full_name,
        user_type="founder" if principal.is_founder else "client_user",
        tenant_id=principal.tenant_id,
        corporate_scope=principal.corporate_scope,
        auth_provider=principal.auth_provider,
        permissions=sorted(principal.permissions),
    )


@router.post("/login", response_model=TokenOut)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenOut:
    return _issue(db, payload.email, payload.password, request)


@router.post("/token", response_model=TokenOut, include_in_schema=True)
def token(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenOut:
    """OAuth2 password flow, so the OpenAPI docs can authenticate."""
    return _issue(db, form.username, form.password, request)


@router.get("/me", response_model=PrincipalOut)
def me(principal: Principal = Depends(get_principal)) -> PrincipalOut:
    return _principal_out(principal)


@router.get("/users", response_model=list[dict])
def list_identity_users(
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("identity:read")),
) -> list[dict]:
    """Agent and user identities visible to the caller."""
    # The permission is a dependency rather than an inline check, so a route that
    # forgets one is visible to tests/test_permission_coverage.py instead of
    # looking guarded because someone wrote an if.

    users = db.execute(select(User).order_by(User.email)).scalars().all()
    return [
        {
            "id": str(user.id),
            "email": user.email,
            "user_type": user.user_type,
            "status": user.status.value,
            "tenant_id": str(user.tenant_id) if user.tenant_id else None,
        }
        for user in users
    ]


def _session_row(db: Session, request: Request) -> UserSession:
    header = request.headers.get("Authorization", "")
    _, _, token = header.partition(" ")
    token_id = token_id_of(token.strip())
    session_row = (
        db.execute(select(UserSession).where(UserSession.token_id == token_id)).scalar_one_or_none()
        if token_id
        else None
    )
    if session_row is None:
        raise NotFound("session not found")
    return session_row


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
) -> None:
    """End the current application session (TIS-001 Part 6.3)."""
    session_row = _session_row(db, request)
    session_row.revoked_at = datetime.now(timezone.utc)
    session_row.revoked_reason = "logout"
    db.flush()


@router.get("/sessions")
def list_sessions(
    principal: Principal = Depends(get_principal), db: Session = Depends(get_db)
) -> list[dict]:
    """Active sessions of the caller, newest first."""
    rows = db.execute(
        select(UserSession)
        .where(UserSession.user_id == principal.user_id, UserSession.revoked_at.is_(None))
        .order_by(UserSession.issued_at.desc())
    ).scalars()
    return [
        {
            "id": str(row.id),
            "issued_at": row.issued_at.isoformat(),
            "expires_at": row.expires_at.isoformat(),
            "ip_address": row.ip_address,
            "user_agent": row.user_agent,
        }
        for row in rows
    ]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_session(
    session_id: uuid.UUID,
    principal: Principal = Depends(get_principal),
    db: Session = Depends(get_db),
) -> None:
    """Revoke one of the caller's own sessions."""
    session_row = db.get(UserSession, session_id)
    if session_row is None or session_row.user_id != principal.user_id:
        raise NotFound("session not found")
    if session_row.revoked_at is None:
        session_row.revoked_at = datetime.now(timezone.utc)
        session_row.revoked_reason = "revoked"
        db.flush()
