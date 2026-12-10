"""Agent registry APIs (ACOS-001 Module ACOS-02, Part 11.1).

Changing an agent's permission profile is a Restricted Action (Part 8.2 D:
"Change security permissions") and therefore requires an approved approval
request. Everything else here is registry maintenance.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import ensure_tenant_access, get_principal, require
from app.core.exceptions import Conflict, NotFound, RuleViolation, ValidationFailure
from app.modules.identity.provider import Principal
from app.core.database import get_db
from app.modules.agents.models import (
    AgentInstance,
    AgentPermission,
    AgentRole,
    AgentStatus,
    AgentVersion,
)
from app.modules.agents.naming import runtime_instance_name
from app.modules.organization.models import Department
from app.modules.agents.schemas import (
    AgentVersionCreate,
    AgentInstanceCreate,
    AgentInstanceOut,
    AgentPermissionOut,
    AgentPermissionSet,
    AgentRoleCreate,
    AgentRoleOut,
    AgentRoleUpdate,
    AgentStatusChange,
)
from app.approval_engine import service as approval_service
from app.modules.audit import service as audit

router = APIRouter(tags=["agent"])

# Derived from the lifecycle order in ACOS-001 Part 10.4 (Role Designed ->
# Created -> Configured -> ... -> Production Approved -> Suspended/Retired).
ALLOWED_TRANSITIONS: dict[AgentStatus, set[AgentStatus]] = {
    AgentStatus.PROPOSED: {AgentStatus.DEVELOPMENT, AgentStatus.RETIRED},
    AgentStatus.DEVELOPMENT: {AgentStatus.TESTING, AgentStatus.PROPOSED, AgentStatus.RETIRED},
    AgentStatus.TESTING: {AgentStatus.PILOT, AgentStatus.DEVELOPMENT, AgentStatus.RETIRED},
    AgentStatus.PILOT: {AgentStatus.ACTIVE, AgentStatus.TESTING, AgentStatus.RETIRED},
    AgentStatus.ACTIVE: {AgentStatus.SUSPENDED, AgentStatus.RETIRED},
    AgentStatus.SUSPENDED: {AgentStatus.ACTIVE, AgentStatus.RETIRED},
    AgentStatus.RETIRED: set(),
}


def _get_role(db: Session, agent_id: uuid.UUID) -> AgentRole:
    role = db.get(AgentRole, agent_id)
    if role is None:
        raise NotFound("agent role not found")
    return role


@router.get("/agents", response_model=list[AgentRoleOut])
def list_agents(
    department_code: str | None = Query(default=None, max_length=16),
    status: AgentStatus | None = Query(default=None),
    q: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:read")),
) -> list[AgentRole]:
    statement = select(AgentRole).order_by(AgentRole.agent_code)
    if department_code:
        statement = statement.join(Department, AgentRole.department_id == Department.id).where(
            Department.department_code == department_code
        )
    if status is not None:
        statement = statement.where(AgentRole.role_status == status)
    if q:
        pattern = f"%{q}%"
        statement = statement.where(
            or_(AgentRole.agent_name.ilike(pattern), AgentRole.agent_code.ilike(pattern))
        )
    return list(db.execute(statement).scalars())


@router.post("/agents", response_model=AgentRoleOut, status_code=201)
def register_agent_role(
    payload: AgentRoleCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> AgentRole:
    if db.get(Department, payload.department_id) is None:
        raise NotFound("department not found")
    if db.execute(select(AgentRole).where(AgentRole.agent_code == payload.agent_code)).scalar_one_or_none():
        raise Conflict("agent role code already exists")

    data = payload.model_dump()
    manager_code = data.get("manager_agent_code")
    manager = None
    if manager_code:
        manager = db.execute(
            select(AgentRole).where(AgentRole.agent_code == manager_code)
        ).scalar_one_or_none()

    role = AgentRole(**data)
    if manager is not None:
        role.manager_role_id = manager.id
    db.add(role)
    db.flush()
    audit.record(
        db,
        event_type="agent_role.registered",
        entity_type="agent_role",
        entity_id=role.id,
        actor_user_id=principal.user_id,
        summary=f"agent role {role.agent_code} registered",
    )
    return role


@router.get("/agents/{agent_id}", response_model=AgentRoleOut)
def get_agent(
    agent_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:read")),
) -> AgentRole:
    return _get_role(db, agent_id)


@router.patch("/agents/{agent_id}", response_model=AgentRoleOut)
def update_agent(
    agent_id: uuid.UUID,
    payload: AgentRoleUpdate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> AgentRole:
    role = _get_role(db, agent_id)
    changes = payload.model_dump(exclude_unset=True)
    if "department_id" in changes and db.get(Department, changes["department_id"]) is None:
        raise NotFound("department not found")
    for field, value in changes.items():
        setattr(role, field, value)
    db.flush()
    audit.record(
        db,
        event_type="agent_role.updated",
        entity_type="agent_role",
        entity_id=role.id,
        actor_user_id=principal.user_id,
        summary=f"agent role {role.agent_code} updated",
        payload={"changed": sorted(changes)},
    )
    return role


@router.post("/agents/{agent_id}/status", response_model=AgentRoleOut)
def change_agent_status(
    agent_id: uuid.UUID,
    payload: AgentStatusChange,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> AgentRole:
    role = _get_role(db, agent_id)
    if payload.status is role.role_status:
        raise Conflict(f"agent role is already {payload.status.value}")
    if payload.status not in ALLOWED_TRANSITIONS[role.role_status]:
        raise RuleViolation(
            f"cannot move agent role from {role.role_status.value} to {payload.status.value}",
            details={
                "allowed": sorted(status.value for status in ALLOWED_TRANSITIONS[role.role_status])
            },
        )
    previous = role.role_status
    role.role_status = payload.status
    db.flush()
    audit.record(
        db,
        event_type="agent_role.role_status_changed",
        entity_type="agent_role",
        entity_id=role.id,
        actor_user_id=principal.user_id,
        summary=f"agent role {role.agent_code}: {previous.value} -> {payload.status.value}",
        payload={"from": previous.value, "to": payload.status.value, "reason": payload.reason},
    )
    return role


def _set_status(
    db: Session, role: AgentRole, status: AgentStatus, principal: Principal, reason: str
) -> AgentRole:
    if role.role_status is status:
        raise Conflict(f"agent role is already {status.value}")
    if status not in ALLOWED_TRANSITIONS[role.role_status]:
        raise RuleViolation(
            f"cannot move agent role from {role.role_status.value} to {status.value}",
            details={"allowed": sorted(item.value for item in ALLOWED_TRANSITIONS[role.role_status])},
        )
    previous = role.role_status
    role.role_status = status
    db.flush()
    audit.record(
        db,
        event_type="agent_role.role_status_changed",
        entity_type="agent_role",
        entity_id=role.id,
        actor_user_id=principal.user_id,
        summary=f"agent role {role.agent_code}: {previous.value} -> {status.value}",
        payload={"from": previous.value, "to": status.value, "reason": reason},
    )
    return role


@router.post("/agents/{agent_id}/activate", response_model=AgentRoleOut)
def activate_agent(
    agent_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> AgentRole:
    """Request Agent activation (TIS-001 Part 6.5).

    Part 6.5 also requires a controlled change and approval before a version runs
    in production; the approval wiring for that belongs to Milestone 6, so this
    endpoint records the status change and the audit event only.
    """
    return _set_status(db, _get_role(db, agent_id), AgentStatus.ACTIVE, principal, "activate")


@router.post("/agents/{agent_id}/suspend", response_model=AgentRoleOut)
def suspend_agent(
    agent_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> AgentRole:
    return _set_status(db, _get_role(db, agent_id), AgentStatus.SUSPENDED, principal, "suspend")


@router.get("/agents/{agent_id}/versions")
def list_agent_versions(
    agent_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:read")),
) -> list[dict]:
    _get_role(db, agent_id)
    versions = db.execute(
        select(AgentVersion)
        .where(AgentVersion.agent_role_id == agent_id)
        .order_by(AgentVersion.created_at)
    ).scalars()
    return [
        {
            "id": str(version.id),
            "version_number": version.version_number,
            "status": version.status,
            "approved_at": version.approved_at.isoformat() if version.approved_at else None,
            # The prompt is what the version *is* (TIS-001 F-03 "Review Prompt
            # Version"), so the monitor can read it rather than guess at it.
            "system_prompt": version.system_prompt,
            "configuration": version.configuration,
            "created_at": version.created_at.isoformat(),
        }
        for version in versions
    ]


@router.post("/agents/{agent_id}/versions", status_code=201)
def create_agent_version(
    agent_id: uuid.UUID,
    payload: AgentVersionCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> dict:
    """Register a new version. It starts as ``draft``: TIS-001 Part 4.3 B only
    allows an approved version to run in production."""
    _get_role(db, agent_id)
    existing = db.execute(
        select(AgentVersion).where(
            AgentVersion.agent_role_id == agent_id,
            AgentVersion.version_number == payload.version_number,
        )
    ).scalar_one_or_none()
    if existing is not None:
        # A duplicate version number used to surface as a 500 from the unique
        # constraint. The client asked for a state the registry already holds,
        # so say that plainly.
        raise Conflict(f"version {payload.version_number} already exists for this agent")
    version = AgentVersion(agent_role_id=agent_id, **payload.model_dump())
    db.add(version)
    db.flush()
    audit.record(
        db,
        event_type="agent_version.created",
        entity_type="agent_version",
        entity_id=version.id,
        actor_user_id=principal.user_id,
        summary=f"agent version {version.version_number} created",
    )
    return {"id": str(version.id), "version_number": version.version_number}


@router.post("/agents/{agent_id}/versions/{version_id}/approve")
def approve_agent_version(
    agent_id: uuid.UUID,
    version_id: uuid.UUID,
    approval_request_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> dict:
    """Move a version from draft to approved, but only behind an approval.

    TIS-001 Part 6.5: "Agent production activation must go through a controlled
    change and approval process." The approval request has to be approved
    already, and it has to name this exact version.
    """
    from datetime import datetime, timezone

    from app.modules.approvals.models import ApprovalRequest, ApprovalStatus

    role = _get_role(db, agent_id)
    version = db.get(AgentVersion, version_id)
    if version is None or version.agent_role_id != role.id:
        raise NotFound("agent version not found for this role")
    request = db.get(ApprovalRequest, approval_request_id)
    if request is None:
        raise NotFound("approval request not found")
    if request.status is not ApprovalStatus.APPROVED:
        raise RuleViolation(
            "the approval request is not approved; a version cannot be approved without one",
            details={"status": request.status.value},
        )
    if request.target_type != "agent_version" or request.target_id != str(version.id):
        raise RuleViolation("the approval request does not cover this version")

    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    db.flush()
    audit.record(
        db,
        event_type="agent_version.approved",
        entity_type="agent_version",
        entity_id=version.id,
        actor_user_id=principal.user_id,
        summary=f"agent version {role.agent_code} v{version.version_number} approved",
        payload={"approval_request_id": str(request.id)},
    )
    return {
        "id": str(version.id),
        "status": version.status,
        "approved_at": version.approved_at.isoformat(),
        "approval_request_id": str(request.id),
    }


@router.get("/agents/{agent_id}/permissions", response_model=list[AgentPermissionOut])
def list_agent_permissions(
    agent_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:read")),
) -> list[AgentPermission]:
    _get_role(db, agent_id)
    return list(
        db.execute(
            select(AgentPermission)
            .where(AgentPermission.agent_role_id == agent_id)
            .order_by(AgentPermission.permission_code)
        ).scalars()
    )


@router.put("/agents/{agent_id}/permissions", response_model=list[AgentPermissionOut])
def set_agent_permissions(
    agent_id: uuid.UUID,
    payload: AgentPermissionSet,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:restricted_action")),
) -> list[AgentPermission]:
    """Restricted action: requires an approved approval request (Part 8.2 D)."""
    role = _get_role(db, agent_id)
    request = approval_service.require_approved(
        db,
        request_id=payload.approval_request_id,
        requested_action="agent.permissions.update",
        target_type="agent_role",
        target_id=str(role.id),
    )
    for existing in db.execute(
        select(AgentPermission).where(AgentPermission.agent_role_id == role.id)
    ).scalars():
        db.delete(existing)
    db.flush()
    created: list[AgentPermission] = []
    for item in payload.permissions:
        permission = AgentPermission(
            agent_role_id=role.id,
            permission_code=item.permission_code,
            client_scope=item.client_scope,
            data_classification=item.data_classification,
            requires_approval=item.requires_approval,
            approval_type=item.approval_type,
            granted_by_user_id=principal.user_id,
            approval_request_id=request.id,
        )
        db.add(permission)
        created.append(permission)
    db.flush()
    approval_service.mark_executed(db, request)
    audit.record(
        db,
        event_type="agent_role.permissions_changed",
        entity_type="agent_role",
        entity_id=role.id,
        actor_user_id=principal.user_id,
        summary=f"agent role {role.agent_code} permissions replaced ({len(created)} entries)",
        payload={
            "approval_request_id": str(request.id),
            "permission_codes": [item.permission_code for item in payload.permissions],
        },
    )
    return created


def _instance_out(instance: AgentInstance, agent_code: str | None) -> AgentInstanceOut:
    """An instance as the API shows it, with the one fact an operator cannot infer.

    The runner does not choose among instances: it uses the row whose name is
    derived from the role and the tenant, and creates it when it is missing. An
    instance registered under any other name is a real record that no run will
    ever be hosted by, so the row says so instead of leaving it to be discovered
    from an empty run history.
    """
    return AgentInstanceOut(
        id=instance.id,
        created_at=instance.created_at,
        updated_at=instance.updated_at,
        agent_role_id=instance.agent_role_id,
        agent_version_id=instance.agent_version_id,
        tenant_id=instance.client_id,
        name=instance.instance_name,
        status=instance.status,
        used_by_runtime=agent_code is not None
        and instance.instance_name == runtime_instance_name(agent_code, instance.client_id),
    )


@router.get("/agent-instances", response_model=list[AgentInstanceOut])
def list_agent_instances(
    agent_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:read")),
) -> list[AgentInstanceOut]:
    statement = select(AgentInstance).order_by(AgentInstance.created_at)
    if agent_id is not None:
        statement = statement.where(AgentInstance.agent_role_id == agent_id)
    rows = list(db.execute(statement).scalars())
    if not rows:
        return []
    codes = dict(
        db.execute(
            select(AgentRole.id, AgentRole.agent_code).where(
                AgentRole.id.in_({row.agent_role_id for row in rows})
            )
        ).all()
    )
    return [_instance_out(row, codes.get(row.agent_role_id)) for row in rows]


@router.post("/agent-instances", response_model=AgentInstanceOut, status_code=201)
def create_agent_instance(
    payload: AgentInstanceCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> AgentInstanceOut:
    role = _get_role(db, payload.agent_role_id)
    # An instance can be bound to a client, and the binding is a tenant boundary:
    # a client user may only bind one inside their own tenant.
    if payload.tenant_id is not None:
        ensure_tenant_access(principal, payload.tenant_id)
    instance = AgentInstance(
        agent_role_id=role.id,
        agent_version_id=payload.agent_version_id,
        client_id=payload.tenant_id,
        instance_name=payload.name,
    )
    db.add(instance)
    try:
        db.flush()
    except IntegrityError:
        # One instance per role, tenant and name (DBI-001 16.4). A second one is
        # the same instance asked for twice, not a new one.
        db.rollback()
        raise ValidationFailure(
            "this agent already has an instance with that name in this tenant",
            details={
                "agent_role_id": str(role.id),
                "tenant_id": str(payload.tenant_id),
                "name": payload.name,
            },
        ) from None
    audit.record(
        db,
        event_type="agent_instance.created",
        entity_type="agent_instance",
        entity_id=instance.id,
        tenant_id=payload.tenant_id,
        actor_user_id=principal.user_id,
        summary=f"instance of {role.agent_code} created",
    )
    return _instance_out(instance, role.agent_code)
