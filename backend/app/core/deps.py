"""Request dependencies: authentication, tenant scope and permission checks."""
from __future__ import annotations

import uuid
from collections.abc import Callable

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.exceptions import Forbidden, NotFound, Unauthorized
from app.modules.identity.provider import Principal, get_identity_provider
from app.core.database import get_db
from app.core.database import apply_scope


def get_principal(request: Request, db: Session = Depends(get_db)) -> Principal:
    """Authenticate the caller and set the database tenant scope.

    The scope comes from the persisted user record, never from a header or body
    field, so an agent or client cannot widen it by asking (ACOS-001 Part 7.5).
    """
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise Unauthorized("bearer token required")
    provider = get_identity_provider()
    principal = provider.principal_from_token(db, token.strip())
    apply_scope(db, principal.tenant_id, principal.corporate_scope)
    request.state.principal = principal
    return principal


def require(permission: str) -> Callable[..., Principal]:
    """Route guard for one permission code, e.g. ``agent:controlled_write``."""

    def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        if not principal.has(permission):
            raise Forbidden(
                f"missing permission: {permission}", details={"required_permission": permission}
            )
        return principal

    return dependency


def require_any(*permissions: str) -> Callable[..., Principal]:
    def dependency(principal: Principal = Depends(get_principal)) -> Principal:
        if not any(principal.has(code) for code in permissions):
            raise Forbidden(
                "missing permission", details={"required_any_of": list(permissions)}
            )
        return principal

    return dependency


def require_corporate(principal: Principal = Depends(get_principal)) -> Principal:
    """Corporate registry maintenance is not available inside a client tenant."""
    if not principal.corporate_scope:
        raise Forbidden("this operation requires corporate scope")
    return principal


def ensure_tenant_access(principal: Principal, tenant_id: uuid.UUID | None) -> None:
    """Reject cross-tenant reads with 404 so existence is not disclosed.

    Row level security is the enforcement layer; this is the application-level
    check ACOS-001 Part 7.3 requires alongside it.
    """
    if principal.corporate_scope:
        return
    if tenant_id is None or principal.tenant_id is None or principal.tenant_id != tenant_id:
        raise NotFound("resource not found")


def effective_tenant_filter(principal: Principal) -> uuid.UUID | None:
    """Tenant to filter list queries by, or None for a corporate caller."""
    return None if principal.corporate_scope else principal.tenant_id
