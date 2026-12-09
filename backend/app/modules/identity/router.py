"""Identity APIs (ACOS-001 Part 11.1: authentication, session authorization,
user permissions, agent identity)."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_principal
from app.core.config import settings
from app.core.exceptions import Forbidden, Unauthorized
from app.modules.identity.provider import Principal, LocalPasswordProvider, build_principal
from app.core.security import create_access_token
from app.core.database import get_db
from app.modules.identity.models import User
from app.modules.identity.schemas import LoginRequest, PrincipalOut, TokenOut

router = APIRouter(prefix="/auth", tags=["identity"])


def _issue(db: Session, email: str, password: str) -> TokenOut:
    if settings.auth_provider != "local":
        raise Forbidden("password authentication is disabled; present an OIDC bearer token")
    provider = LocalPasswordProvider()
    user = provider.authenticate(db, email, password)
    if user.status.value != "active":
        raise Unauthorized("user is not active")
    principal = build_principal(db, user, provider.name)
    user.last_login_at = datetime.now(timezone.utc)
    db.flush()
    token = create_access_token(
        subject=user.id,
        email=user.email,
        tenant_id=user.tenant_id,
        corporate_scope=principal.corporate_scope,
        is_founder=user.is_founder,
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
        full_name=principal.full_name,
        is_founder=principal.is_founder,
        tenant_id=principal.tenant_id,
        corporate_scope=principal.corporate_scope,
        auth_provider=principal.auth_provider,
        permissions=sorted(principal.permissions),
    )


@router.post("/login", response_model=TokenOut)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenOut:
    return _issue(db, payload.email, payload.password)


@router.post("/token", response_model=TokenOut, include_in_schema=True)
def token(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> TokenOut:
    """OAuth2 password flow, so the OpenAPI docs can authenticate."""
    return _issue(db, form.username, form.password)


@router.get("/me", response_model=PrincipalOut)
def me(principal: Principal = Depends(get_principal)) -> PrincipalOut:
    return _principal_out(principal)


@router.get("/users", response_model=list[dict])
def list_identity_users(
    principal: Principal = Depends(get_principal), db: Session = Depends(get_db)
) -> list[dict]:
    """Agent and user identities visible to the caller."""
    if not principal.has("identity:read"):
        raise Forbidden("missing permission: identity:read")
    users = db.execute(select(User).order_by(User.email)).scalars().all()
    return [
        {
            "id": str(user.id),
            "email": user.email,
            "is_founder": user.is_founder,
            "status": user.status.value,
            "tenant_id": str(user.tenant_id) if user.tenant_id else None,
        }
        for user in users
    ]
