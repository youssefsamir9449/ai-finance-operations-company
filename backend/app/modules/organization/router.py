"""Organization registry APIs (ACOS-001 Module ACOS-01, Part 11.1)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_principal, require
from app.core.exceptions import Conflict, NotFound
from app.modules.identity.provider import Principal
from app.core.database import get_db
from app.modules.agents.models import AgentRole
from app.modules.organization.models import (
    Department,
    Organization,
    Position,
    ReportingRelationship,
)
from app.modules.organization.schemas import (
    DepartmentCreate,
    DepartmentOut,
    DepartmentUpdate,
    OrgChartNode,
    OrgChartOut,
    OrganizationCreate,
    OrganizationOut,
    PositionCreate,
    PositionOut,
    ReportingRelationshipCreate,
    ReportingRelationshipOut,
)
from app.modules.audit import service as audit

router = APIRouter(tags=["organization"])


@router.get("/organizations", response_model=list[OrganizationOut])
def list_organizations(
    db: Session = Depends(get_db), principal: Principal = Depends(require("organization:read"))
) -> list[Organization]:
    return list(db.execute(select(Organization).order_by(Organization.name)).scalars())


@router.post("/organizations", response_model=OrganizationOut, status_code=201)
def create_organization(
    payload: OrganizationCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("organization:controlled_write")),
) -> Organization:
    if db.execute(select(Organization).where(Organization.name == payload.name)).scalar_one_or_none():
        raise Conflict("organization name already exists")
    organization = Organization(**payload.model_dump())
    db.add(organization)
    db.flush()
    audit.record(
        db,
        event_type="organization.created",
        entity_type="organization",
        entity_id=organization.id,
        actor_user_id=principal.user_id,
        summary=f"organization {organization.name} created",
    )
    return organization


@router.get("/organizations/{organization_id}", response_model=OrganizationOut)
def get_organization(
    organization_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("organization:read")),
) -> Organization:
    organization = db.get(Organization, organization_id)
    if organization is None:
        raise NotFound("organization not found")
    return organization


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(
    db: Session = Depends(get_db), principal: Principal = Depends(require("organization:read"))
) -> list[Department]:
    return list(db.execute(select(Department).order_by(Department.department_code)).scalars())


@router.post("/departments", response_model=DepartmentOut, status_code=201)
def create_department(
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("organization:controlled_write")),
) -> Department:
    organization = db.execute(select(Organization).limit(1)).scalar_one_or_none()
    if organization is None:
        raise NotFound("no organization exists yet")
    if db.execute(select(Department).where(Department.department_code == payload.department_code)).scalar_one_or_none():
        raise Conflict("department code already exists")
    department = Department(organization_id=organization.id, **payload.model_dump())
    db.add(department)
    db.flush()
    audit.record(
        db,
        event_type="department.created",
        entity_type="department",
        entity_id=department.id,
        actor_user_id=principal.user_id,
        summary=f"department {department.department_code} created",
    )
    return department


@router.get("/departments/{department_id}", response_model=DepartmentOut)
def get_department(
    department_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("organization:read")),
) -> Department:
    department = db.get(Department, department_id)
    if department is None:
        raise NotFound("department not found")
    return department


@router.patch("/departments/{department_id}", response_model=DepartmentOut)
def update_department(
    department_id: uuid.UUID,
    payload: DepartmentUpdate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("organization:controlled_write")),
) -> Department:
    department = db.get(Department, department_id)
    if department is None:
        raise NotFound("department not found")
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(department, field, value)
    db.flush()
    audit.record(
        db,
        event_type="department.updated",
        entity_type="department",
        entity_id=department.id,
        actor_user_id=principal.user_id,
        summary=f"department {department.department_code} updated",
        payload={"changed": sorted(changes)},
    )
    return department


@router.get("/departments/{department_id}/positions", response_model=list[PositionOut])
def list_department_positions(
    department_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("organization:read")),
) -> list[Position]:
    return list(
        db.execute(
            select(Position).where(Position.department_id == department_id).order_by(Position.code)
        ).scalars()
    )


@router.get("/positions", response_model=list[PositionOut])
def list_positions(
    department_code: str | None = Query(default=None, max_length=16),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("organization:read")),
) -> list[Position]:
    statement = select(Position).order_by(Position.code)
    if department_code:
        statement = statement.join(Department, Position.department_id == Department.id).where(
            Department.department_code == department_code
        )
    return list(db.execute(statement).scalars())


@router.post("/positions", response_model=PositionOut, status_code=201)
def create_position(
    payload: PositionCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("organization:controlled_write")),
) -> Position:
    if db.get(Department, payload.department_id) is None:
        raise NotFound("department not found")
    if db.execute(select(Position).where(Position.code == payload.code)).scalar_one_or_none():
        raise Conflict("position code already exists")
    position = Position(**payload.model_dump())
    db.add(position)
    db.flush()
    audit.record(
        db,
        event_type="position.created",
        entity_type="position",
        entity_id=position.id,
        actor_user_id=principal.user_id,
        summary=f"position {position.code} created",
    )
    return position


@router.get("/reporting-relationships", response_model=list[ReportingRelationshipOut])
def list_reporting_relationships(
    db: Session = Depends(get_db), principal: Principal = Depends(require("organization:read"))
) -> list[ReportingRelationship]:
    return list(
        db.execute(
            select(ReportingRelationship).order_by(ReportingRelationship.created_at)
        ).scalars()
    )


@router.post("/reporting-relationships", response_model=ReportingRelationshipOut, status_code=201)
def create_reporting_relationship(
    payload: ReportingRelationshipCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("organization:controlled_write")),
) -> ReportingRelationship:
    if db.get(AgentRole, payload.subordinate_role_id) is None:
        raise NotFound("subordinate role not found")
    if payload.manager_role_id and db.get(AgentRole, payload.manager_role_id) is None:
        raise NotFound("manager role not found")
    if payload.manager_role_id is not None and payload.manager_role_id == payload.subordinate_role_id:
        raise ValidationFailure("a role cannot report to itself")
    relationship = ReportingRelationship(**payload.model_dump())
    db.add(relationship)
    db.flush()
    audit.record(
        db,
        event_type="reporting_relationship.created",
        entity_type="reporting_relationship",
        entity_id=relationship.id,
        actor_user_id=principal.user_id,
        summary="reporting relationship created",
    )
    return relationship


@router.get("/organization", response_model=OrganizationOut)
def get_organization(
    db: Session = Depends(get_db), principal: Principal = Depends(require("organization:read"))
) -> Organization:
    """Retrieve the organization profile (TIS-001 Part 6.4)."""
    organization = db.execute(select(Organization).limit(1)).scalar_one_or_none()
    if organization is None:
        raise NotFound("no organization exists yet")
    return organization


@router.get("/organization/chart", response_model=OrgChartOut)
@router.get("/org-chart", response_model=OrgChartOut)
def org_chart(
    db: Session = Depends(get_db), principal: Principal = Depends(require("organization:read"))
) -> OrgChartOut:
    """Organization hierarchy, built from Agent roles and their reporting lines.

    TIS-001 Part 4.3 A puts reporting relationships between Agent roles, so the
    chart reads ``agent_roles`` rather than the ACOS-001 position registry.
    """
    organization = db.execute(select(Organization).limit(1)).scalar_one_or_none()
    departments = list(
        db.execute(select(Department).order_by(Department.department_code)).scalars()
    )
    roles = {role.id: role for role in db.execute(select(AgentRole)).scalars()}
    department_by_id = {department.id: department for department in departments}

    lines: list[OrgChartNode] = []
    for relationship in db.execute(
        select(ReportingRelationship).order_by(ReportingRelationship.created_at)
    ).scalars():
        subordinate = roles.get(relationship.subordinate_role_id)
        if subordinate is None:
            continue
        manager = roles.get(relationship.manager_role_id)
        department = department_by_id.get(subordinate.department_id)
        lines.append(
            OrgChartNode(
                code=subordinate.agent_code,
                title=subordinate.job_title,
                department_code=department.department_code if department else "",
                reports_to=manager.agent_code if manager else relationship.manager_label,
                relationship_type=relationship.relationship_type.value,
            )
        )

    department_rows = []
    for department in departments:
        head = roles.get(department.head_agent_role_id)
        department_rows.append(
            {
                "code": department.department_code,
                "name": department.department_name,
                "head_agent_code": head.agent_code if head else None,
                "head_agent_name": head.agent_name if head else None,
                "parent_department_id": str(department.parent_department_id)
                if department.parent_department_id
                else None,
                "status": department.status.value,
            }
        )
    return OrgChartOut(
        organization=organization.name if organization else "",
        departments=department_rows,
        reporting_lines=lines,
    )
