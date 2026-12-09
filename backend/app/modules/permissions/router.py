"""Permission management (ACOS-001 Module ACOS-08 groundwork, Part 8.1).

Granting permissions is a Restricted Action ("Change security permissions",
Part 8.2 D), so role and user-role changes require an approved approval request.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import ensure_tenant_access, require
from app.core.exceptions import Conflict, NotFound, ValidationFailure
from app.modules.identity.provider import Principal
from app.core.security import hash_password
from app.core.database import get_db
from app.modules.identity.models import ClientUser, Permission, Role, RolePermission, User, UserRole
from app.modules.permissions.schemas import (
    PermissionOut,
    RoleCreate,
    RoleOut,
    RolePermissionsSet,
    UserCreate,
    UserOut,
    UserRolesSet,
)
from app.approval_engine import service as approval_service
from app.modules.audit import service as audit

router = APIRouter(tags=["permission"])


def _role_out(role: Role) -> RoleOut:
    return RoleOut(
        id=role.id,
        created_at=role.created_at,
        updated_at=role.updated_at,
        code=role.code,
        name=role.name,
        description=role.description,
        is_system=role.is_system,
        permissions=[
            PermissionOut.model_validate(permission) for permission in role.permissions
        ],
    )


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        created_at=user.created_at,
        updated_at=user.updated_at,
        email=user.email,
        display_name=user.display_name,
        user_type=user.user_type,
        status=user.status.value,
        tenant_id=user.tenant_id,
        roles=[role.code for role in user.roles],
    )


@router.get("/permissions", response_model=list[PermissionOut])
def list_permissions(
    db: Session = Depends(get_db), principal: Principal = Depends(require("identity:read"))
) -> list[Permission]:
    return list(db.execute(select(Permission).order_by(Permission.permission_code)).scalars())


@router.get("/roles", response_model=list[RoleOut])
def list_roles(
    db: Session = Depends(get_db), principal: Principal = Depends(require("identity:read"))
) -> list[RoleOut]:
    roles = db.execute(select(Role).order_by(Role.code)).scalars()
    return [_role_out(role) for role in roles]


@router.post("/roles", response_model=RoleOut, status_code=201)
def create_role(
    payload: RoleCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("identity:controlled_write")),
) -> RoleOut:
    if db.execute(select(Role).where(Role.code == payload.code)).scalar_one_or_none():
        raise Conflict("role code already exists")
    role = Role(code=payload.code, name=payload.name, description=payload.description)
    db.add(role)
    db.flush()
    audit.record(
        db,
        event_type="role.created",
        entity_type="role",
        entity_id=role.id,
        actor_user_id=principal.user_id,
        summary=f"role {role.code} created",
    )
    return _role_out(role)


@router.put("/roles/{role_id}/permissions", response_model=RoleOut)
def set_role_permissions(
    role_id: uuid.UUID,
    payload: RolePermissionsSet,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("identity:restricted_action")),
) -> RoleOut:
    role = db.get(Role, role_id)
    if role is None:
        raise NotFound("role not found")
    request = approval_service.require_approved(
        db,
        request_id=payload.approval_request_id,
        requested_action="role.permissions.update",
        target_type="role",
        target_id=str(role.id),
    )
    permissions = list(
        db.execute(select(Permission).where(Permission.permission_code.in_(payload.permission_codes))).scalars()
    )
    found = {permission.permission_code for permission in permissions}
    missing = sorted(set(payload.permission_codes) - found)
    if missing:
        raise ValidationFailure("unknown permission codes", details={"unknown": missing})
    for link in db.execute(select(RolePermission).where(RolePermission.role_id == role.id)).scalars():
        db.delete(link)
    db.flush()
    for permission in permissions:
        db.add(RolePermission(role_id=role.id, permission_id=permission.id))
    db.flush()
    approval_service.mark_executed(db, request)
    audit.record(
        db,
        event_type="role.permissions_changed",
        entity_type="role",
        entity_id=role.id,
        actor_user_id=principal.user_id,
        summary=f"role {role.code} permissions set ({len(permissions)} codes)",
        payload={"approval_request_id": str(request.id), "codes": payload.permission_codes},
    )
    db.refresh(role)
    return _role_out(role)


@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db), principal: Principal = Depends(require("identity:read"))
) -> list[UserOut]:
    users = db.execute(select(User).order_by(User.email)).scalars()
    return [_user_out(user) for user in users]


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("identity:controlled_write")),
) -> UserOut:
    email = payload.email.lower()
    if db.execute(select(User).where(User.email == email)).scalar_one_or_none():
        raise Conflict("user email already exists")
    if payload.is_founder and not principal.is_founder:
        raise ValidationFailure("only a founder can create another founder account")
    # A user bound to a client is that client's portal identity, so creating one
    # in another tenant is a tenant boundary and not a permission detail.
    if payload.tenant_id is not None:
        ensure_tenant_access(principal, payload.tenant_id)
    user = User(
        email=email,
        display_name=payload.display_name or payload.email,
        external_subject=payload.email,
        password_hash=hash_password(payload.password) if payload.password else None,
        user_type="founder" if payload.is_founder else "client_user",
        tenant_id=payload.tenant_id,
    )
    db.add(user)
    db.flush()
    if payload.tenant_id is not None:
        # TIS-001 Part 4.3 H: a portal identity is bound to its client tenant.
        db.add(
            ClientUser(
                tenant_id=payload.tenant_id, client_id=payload.tenant_id, user_id=user.id
            )
        )
        db.flush()
    if payload.role_codes:
        roles = list(
            db.execute(select(Role).where(Role.code.in_(payload.role_codes))).scalars()
        )
        unknown = sorted(set(payload.role_codes) - {role.code for role in roles})
        if unknown:
            raise ValidationFailure("unknown role codes", details={"unknown": unknown})
        for role in roles:
            db.add(UserRole(user_id=user.id, role_id=role.id))
        db.flush()
        db.refresh(user)
    audit.record(
        db,
        event_type="user.created",
        entity_type="user",
        entity_id=user.id,
        tenant_id=user.tenant_id,
        actor_user_id=principal.user_id,
        summary=f"user {user.email} created",
    )
    return _user_out(user)


@router.put("/users/{user_id}/roles", response_model=UserOut)
def set_user_roles(
    user_id: uuid.UUID,
    payload: UserRolesSet,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("identity:restricted_action")),
) -> UserOut:
    user = db.get(User, user_id)
    if user is None:
        raise NotFound("user not found")
    request = approval_service.require_approved(
        db,
        request_id=payload.approval_request_id,
        requested_action="user.roles.update",
        target_type="user",
        target_id=str(user.id),
    )
    roles = list(db.execute(select(Role).where(Role.code.in_(payload.role_codes))).scalars())
    unknown = sorted(set(payload.role_codes) - {role.code for role in roles})
    if unknown:
        raise ValidationFailure("unknown role codes", details={"unknown": unknown})
    for link in db.execute(select(UserRole).where(UserRole.user_id == user.id)).scalars():
        db.delete(link)
    db.flush()
    for role in roles:
        db.add(UserRole(user_id=user.id, role_id=role.id))
    db.flush()
    approval_service.mark_executed(db, request)
    audit.record(
        db,
        event_type="user.roles_changed",
        entity_type="user",
        entity_id=user.id,
        tenant_id=user.tenant_id,
        actor_user_id=principal.user_id,
        summary=f"user {user.email} roles set to {payload.role_codes}",
        payload={"approval_request_id": str(request.id)},
    )
    db.refresh(user)
    return _user_out(user)
