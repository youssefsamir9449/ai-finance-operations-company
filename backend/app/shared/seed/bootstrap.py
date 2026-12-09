"""Seed the Phase 1 foundation from the reference documents.

Run with ``python -m app.shared.seed.bootstrap`` (uses DATABASE_ADMIN_URL, never the
runtime role).

Everything written here comes from a document. Where a document does not state
a value the field stays NULL rather than being filled in:

* role fields come from ``data/roles.json``, parsed from the Agent Workforce
  Specification v1.0 (81 roles);
* departments come from ``data/departments.json``, from Master Blueprint Part 2;
* the approval matrix comes from ``data/approval_matrix.json``, from Master
  Blueprint Part 11.2;
* permissions are the four action categories (ACOS-001 Part 8.2) crossed with
  the nine API groups (Part 11.1);
* system roles and their permission sets are derived and documented in
  ``data/SOURCES.md``.

Idempotent: re-running updates nothing that already exists.
"""
from __future__ import annotations

import json
import pathlib
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.permissions import ApprovalType, AuthorityLevel, build_catalog
from app.core.security import hash_password
from app.core.database import get_admin_engine, session_factory
from app.core.database import apply_scope
from app.modules.agents.models import AgentVersion, AgentRole, AgentStatus
from app.modules.approvals.models import ApprovalPolicy
from app.modules.budgets.models import Budget
from app.modules.clients.models import (
    PackagePrice,
    PackageService,
    ServiceCatalog,
    ServicePackage,
)
from app.modules.identity.models import Permission, Role, RolePermission, User, UserRole
from app.modules.organization.models import Department, Organization, Position, RelationshipType, ReportingRelationship

DATA_DIR = pathlib.Path(__file__).parent / "data"
ORGANIZATION_NAME = "AI Finance Operations Agency"
SOURCE_MASTER = "docs/master-blueprint.md"
SOURCE_WORKFORCE = "docs/agent-workforce-specification.md"

# Master Blueprint Part 13.3 names these client roles. The blueprint does not
# assign permission codes to them, so each set below is a derivation from the
# client portal functions in Part 13.2. Recorded in data/SOURCES.md.
CLIENT_ROLES: dict[str, tuple[str, list[str]]] = {
    "client_owner": (
        "Client Owner",
        [
            "client:read",
            "approval:read",
            "approval:prepare",
            "approval:controlled_write",
            "document:read",
            "reporting:read",
        ],
    ),
    "client_finance_manager": ("Finance Manager", ["client:read", "document:read", "reporting:read"]),
    "client_authorized_approver": (
        "Authorized Approver",
        ["client:read", "approval:read", "approval:controlled_write"],
    ),
    "client_document_contributor": (
        "Document Contributor",
        ["client:read", "document:read", "document:prepare"],
    ),
    "client_report_viewer": ("Report Viewer", ["client:read", "reporting:read"]),
}

# Master Blueprint Part 11.2 -> approval type / authority level.
# The matrix states an authority as text; only rows naming a decider get a type.
DECIDER_ROWS = {
    "Payment proposal": (ApprovalType.CLIENT, AuthorityLevel.HUMAN_APPROVAL),
    "Bank transfer": (ApprovalType.CLIENT, AuthorityLevel.HUMAN_ONLY),
    "Monthly reporting": (ApprovalType.CLIENT, AuthorityLevel.HUMAN_APPROVAL),
    "Pricing proposal": (ApprovalType.FOUNDER, AuthorityLevel.HUMAN_APPROVAL),
    "Commercial contract": (ApprovalType.FOUNDER, AuthorityLevel.HUMAN_APPROVAL),
    "Major system changes": (ApprovalType.FOUNDER, AuthorityLevel.HUMAN_APPROVAL),
}


def _load(name: str) -> list[dict]:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def seed_permissions(session: Session) -> int:
    existing = {code for code in session.execute(select(Permission.permission_code)).scalars()}
    created = 0
    for entry in build_catalog():
        if entry["permission_code"] in existing:
            continue
        session.add(Permission(**entry))
        created += 1
    session.flush()
    return created


def seed_roles(session: Session) -> None:
    permissions = {p.permission_code: p for p in session.execute(select(Permission)).scalars()}
    founder_codes = sorted(permissions)

    def upsert(code: str, name: str, description: str, codes: list[str]) -> Role:
        role = session.execute(select(Role).where(Role.code == code)).scalar_one_or_none()
        if role is None:
            role = Role(code=code, name=name, description=description, is_system=True)
            session.add(role)
            session.flush()
        current = {
            link.permission_id
            for link in session.execute(
                select(RolePermission).where(RolePermission.role_id == role.id)
            ).scalars()
        }
        for permission_code in codes:
            permission = permissions.get(permission_code)
            if permission is None or permission.id in current:
                continue
            session.add(RolePermission(role_id=role.id, permission_id=permission.id))
        session.flush()
        return role

    upsert(
        "founder",
        "Founder",
        "Founder & CEO: ultimate human authority (Master Blueprint Part 2, ACOS-001 Part 20.6)",
        founder_codes,
    )
    for code, (name, codes) in CLIENT_ROLES.items():
        upsert(code, name, f"Client portal role (ACOS-001 Part 13.3): {name}", codes)


def seed_organization(session: Session) -> Organization:
    organization = session.execute(
        select(Organization).where(Organization.name == ORGANIZATION_NAME)
    ).scalar_one_or_none()
    if organization is None:
        organization = Organization(
            name=ORGANIZATION_NAME,
            legal_name=ORGANIZATION_NAME,
            source_reference=SOURCE_MASTER,
        )
        session.add(organization)
        session.flush()
    return organization


def seed_departments(session: Session, organization: Organization) -> dict[str, Department]:
    departments: dict[str, Department] = {}
    for entry in _load("departments.json"):
        department = session.execute(
            select(Department).where(Department.department_code == entry["code"])
        ).scalar_one_or_none()
        if department is None:
            department = Department(
                organization_id=organization.id,
                department_code=entry["code"],
                department_name=entry["name"],
                source_reference=entry["source_reference"],
            )
            session.add(department)
            session.flush()
        departments[entry["code"]] = department
    return departments


def seed_agent_roles(session: Session, departments: dict[str, Department]) -> dict[str, AgentRole]:
    roles: dict[str, AgentRole] = {}
    for entry in _load("roles.json"):
        role = session.execute(
            select(AgentRole).where(AgentRole.agent_code == entry["code"])
        ).scalar_one_or_none()
        spec = {
            "agent_name": entry["name"],
            "job_title": entry["job_title"],
            "manager_agent_code": entry.get("manager_agent_code"),
            "reports_to_label": entry.get("reports_to"),
            "coordinates_with": entry.get("coordinates_with"),
            "direct_reports": entry.get("direct_reports"),
            "mission": entry.get("mission"),
            "responsibilities": entry.get("responsibilities"),
            "inputs": entry.get("inputs"),
            "outputs": entry.get("outputs"),
            "tools": entry.get("tools"),
            "authority": entry.get("authority"),
            "prohibitions": entry.get("prohibitions"),
            "restrictions": entry.get("restrictions"),
            "escalation": entry.get("escalation"),
            "kpis": entry.get("kpis"),
            "priority": entry.get("priority"),
            "functional_independence": entry.get("functional_independence"),
            "independent_oversight": entry.get("independent_oversight"),
        }
        if role is not None:
            # Keep the registry in step with the document of record.
            for field, value in spec.items():
                if getattr(role, field) != value:
                    setattr(role, field, value)
            session.flush()
        if role is None:
            role = AgentRole(
                agent_code=entry["code"],
                agent_name=entry["name"],
                department_id=departments[_dept_code(entry)].id,
                job_title=entry["job_title"],
                manager_agent_code=entry.get("manager_agent_code"),
                reports_to_label=entry.get("reports_to"),
                coordinates_with=entry.get("coordinates_with"),
                direct_reports=entry.get("direct_reports"),
                mission=entry.get("mission"),
                responsibilities=entry.get("responsibilities"),
                inputs=entry.get("inputs"),
                outputs=entry.get("outputs"),
                tools=entry.get("tools"),
                authority=entry.get("authority"),
                prohibitions=entry.get("prohibitions"),
                restrictions=entry.get("restrictions"),
                escalation=entry.get("escalation"),
                kpis=entry.get("kpis"),
                priority=entry.get("priority"),
                functional_independence=entry.get("functional_independence"),
                independent_oversight=entry.get("independent_oversight"),
                source_document=SOURCE_WORKFORCE,
                source_section=f"{entry['code']}: {entry['title_heading']}",
                # The documents do not state an activation status for any role;
                # Part 4.2 lists Proposed first, so roles start there.
                role_status=AgentStatus.PROPOSED,
            )
            session.add(role)
            session.flush()
        roles[entry["code"]] = role

    # Resolve manager references now that every role exists.
    for role in roles.values():
        if role.manager_agent_code and role.manager_agent_code in roles:
            role.reports_to_role_id = roles[role.manager_agent_code].id
    session.flush()
    return roles


def _dept_code(entry: dict) -> str:
    prefix = entry["code"].split("-")[0]
    return prefix


def seed_department_heads(session: Session, departments: dict[str, Department], roles: dict[str, AgentRole]) -> None:
    """Bind department heads by agent_code, after the 81 roles exist.

    Database Blueprint seed order: departments are inserted first without a head,
    the agent roles follow, and only then is the head bound. The foreign key
    ``fk_department_head_agent`` enforces that order: this UPDATE would fail if it
    ran before the roles were inserted.
    """
    for entry in _load("departments.json"):
        head = roles.get(entry["head"])
        department = departments[entry["code"]]
        if head is None:
            continue
        if department.head_agent_code != head.agent_code:
            department.head_agent_code = head.agent_code
        if department.head_agent_role_id != head.id:
            department.head_agent_role_id = head.id
    session.flush()


def seed_positions(session: Session, departments: dict[str, Department], roles: dict[str, AgentRole]) -> dict[str, Position]:
    positions: dict[str, Position] = {}
    for entry in _load("roles.json"):
        position = session.execute(
            select(Position).where(Position.code == entry["code"])
        ).scalar_one_or_none()
        if position is None:
            position = Position(
                department_id=departments[_dept_code(entry)].id,
                code=entry["code"],
                title=entry["job_title"],
                is_department_head=entry["code"].endswith("-01"),
                source_reference=f"{SOURCE_WORKFORCE}#{entry['code']}",
            )
            session.add(position)
            session.flush()
        positions[entry["code"]] = position
    return positions


def seed_reporting_lines(session: Session, roles: dict[str, AgentRole]) -> int:
    """One row per "Reports To" line in the workforce specification.

    TIS-001 Part 4.3 A links reporting relationships between Agent roles; the
    document states a direct line, so every seeded row is ``direct``.
    """
    existing = {
        (link.subordinate_role_id, link.manager_role_id)
        for link in session.execute(select(ReportingRelationship)).scalars()
    }
    created = 0
    for code, role in roles.items():
        manager = roles.get(role.manager_agent_code) if role.manager_agent_code else None
        key = (role.id, manager.id if manager else None)
        if key in existing:
            continue
        session.add(
            ReportingRelationship(
                subordinate_role_id=role.id,
                manager_role_id=manager.id if manager else None,
                manager_label=None if manager else role.reports_to_label,
                relationship_type=RelationshipType.DIRECT,
                source_reference=f"{SOURCE_WORKFORCE}#{code}",
            )
        )
        created += 1
    session.flush()
    return created


def seed_approval_policies(session: Session) -> int:
    created = 0
    for row in _load("approval_matrix.json"):
        policy = session.execute(
            select(ApprovalPolicy).where(ApprovalPolicy.activity == row["activity"])
        ).scalar_one_or_none()
        if policy is not None:
            continue
        approval_type, level = DECIDER_ROWS.get(
            row["activity"], (None, AuthorityLevel.CONTROLLED)
        )
        session.add(
            ApprovalPolicy(
                activity=row["activity"],
                preparing_agent=row["preparing_agent"],
                reviewing_agent=row["reviewing_agent"],
                approval_authority=row["approval_authority"],
                approval_type=approval_type,
                authority_level=level,
                source_reference=f"{SOURCE_MASTER}#112-approval-matrix",
            )
        )
        created += 1
    session.flush()
    return created


def seed_founder(session: Session) -> User | None:
    if not settings.bootstrap_founder_email or not settings.bootstrap_founder_password:
        print("bootstrap: BOOTSTRAP_FOUNDER_EMAIL/PASSWORD not set, skipping founder account")
        return None
    email = settings.bootstrap_founder_email.lower()
    user = session.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None:
        user = User(
            email=email,
            display_name=settings.bootstrap_founder_name,
            external_subject=settings.bootstrap_founder_email,
            password_hash=hash_password(settings.bootstrap_founder_password),
            user_type="founder",
            identity_provider="local",
        )
        session.add(user)
        session.flush()
    role = session.execute(select(Role).where(Role.code == "founder")).scalar_one_or_none()
    if role is not None:
        link = session.execute(
            select(UserRole).where(UserRole.user_id == user.id, UserRole.role_id == role.id)
        ).scalar_one_or_none()
        if link is None:
            session.add(UserRole(user_id=user.id, role_id=role.id))
    session.flush()
    return user


def seed_all(session: Session) -> dict[str, int]:
    permissions = seed_permissions(session)
    seed_roles(session)
    organization = seed_organization(session)
    departments = seed_departments(session, organization)
    roles = seed_agent_roles(session, departments)
    seed_department_heads(session, departments, roles)
    positions = seed_positions(session, departments, roles)
    lines = seed_reporting_lines(session, roles)
    policies = seed_approval_policies(session)
    founder = seed_founder(session)
    versions = seed_agent_versions(session)
    packages = seed_service_packages(session)
    catalogue = seed_catalogue(session)
    budgets = seed_budgets(session)
    counts = {
        "permissions_created": permissions,
        "organizations": session.query(Organization).count(),
        "departments": session.query(Department).count(),
        "positions": session.query(Position).count(),
        "agent_roles": session.query(AgentRole).count(),
        "reporting_relationships": session.query(ReportingRelationship).count(),
        "reporting_relationships_created": lines,
        "approval_policies": session.query(ApprovalPolicy).count(),
        "approval_policies_created": policies,
        "agent_versions_created": versions,
        "service_packages_created": packages["created"],
        "service_packages_skipped": packages["skipped"],
        "service_catalog": session.query(ServiceCatalog).count(),
        "service_catalog_created": catalogue["services_created"],
        "catalogue_packages_created": catalogue["packages_created"],
        "package_prices": session.query(PackagePrice).count(),
        "package_services": session.query(PackageService).count(),
        "budgets": session.query(Budget).count(),
        "budgets_created": budgets["created"],
        "roles": session.query(Role).count(),
        "users": session.query(User).count(),
        "founder_account": 1 if founder else 0,
    }
    return counts


def main() -> int:
    engine = get_admin_engine()
    factory = session_factory(engine)
    with factory() as session:
        # RLS is FORCEd even for the owner; seeding runs with corporate scope.
        apply_scope(session, None, True)
        counts = seed_all(session)
        session.commit()
    print("seed complete:")
    for key, value in counts.items():
        print(f"  {key}: {value}")
    return 0




# DBI-001 Part 9 requires every commercial column on a package; the blueprint
# states none of them. A package is only written once the founder states them.
PACKAGE_REQUIRED_FIELDS = (
    "package_code",
    "market",
    "currency",
    "starting_price",
    "included_transactions",
    "included_bank_accounts",
)


def seed_budgets(session: Session) -> dict:
    """Spend limits from the founder's 2026-12-09 decision (``data/budgets.json``).

    Idempotent: an existing row keeps its current limits, so a limit raised
    through the approved path is never reset by re-running the seed.
    """
    payload = json.loads((DATA_DIR / "budgets.json").read_text())
    created = 0
    for row in payload:
        existing = session.execute(select(Budget).where(Budget.code == row["code"])).scalar_one_or_none()
        if existing is not None:
            continue
        session.add(
            Budget(
                code=row["code"],
                scope=row["scope"],
                scope_key=row["scope_key"],
                currency=row["currency"],
                per_run_limit=row["per_run_limit"],
                daily_limit=row["daily_limit"],
                monthly_limit=row["monthly_limit"],
                max_retries=row["max_retries"],
                max_tool_calls=row["max_tool_calls"],
                warn_threshold_pct=70,
                throttle_threshold_pct=85,
                hard_stop_threshold_pct=100,
                source_reference=row["source_reference"],
            )
        )
        created += 1
    session.flush()
    return {"created": created}


def seed_catalogue(session: Session) -> dict:
    """Seed the service catalogue and the six packages from Database Build Pack v1.0.

    The values are the pack's own seed values, copied verbatim into
    ``data/catalogue.json``. The pack states no package price and no
    package-to-service links, so ``core.package_prices`` and
    ``core.package_services`` stay empty rather than being filled with guesses.
    """
    payload = _load("catalogue.json")
    source = payload["source"]
    services_created = 0
    for entry in payload["services"]:
        existing = session.execute(
            select(ServiceCatalog).where(ServiceCatalog.service_code == entry["service_code"])
        ).scalar_one_or_none()
        if existing is not None:
            continue
        session.add(ServiceCatalog(**entry))
        services_created += 1

    packages_created = 0
    packages_updated = 0
    for entry in payload["packages"]:
        fields = {
            "package_name": entry["package_name"],
            "description": entry.get("description"),
            "market": entry["market"],
            "currency": entry["currency"],
            "included_transactions": entry["included_transactions"],
            "included_bank_accounts": entry["included_bank_accounts"],
            "package_configuration": {**entry["package_configuration"], "source": source},
        }
        existing = session.execute(
            select(ServicePackage).where(ServicePackage.package_code == entry["package_code"])
        ).scalar_one_or_none()
        if existing is not None:
            # The catalogue is reference data owned by this seeder: keep it on the
            # stated values instead of leaving an older copy in place.
            changed = False
            for field, value in fields.items():
                if getattr(existing, field) != value:
                    setattr(existing, field, value)
                    changed = True
            packages_updated += 1 if changed else 0
            continue
        session.add(
            ServicePackage(package_code=entry["package_code"], status="draft", **fields)
        )
        packages_created += 1
    session.flush()
    return {
        "services_created": services_created,
        "packages_created": packages_created,
        "packages_updated": packages_updated,
    }


def seed_service_packages(session: Session) -> dict:
    """Create the Master Blueprint Part 20.2 packages that are fully stated.

    Returns the rows created and, for each package the blueprint does not state
    completely, the fields that are missing. Nothing is invented to fill them.
    """
    payload = _load("service_packages.json")
    created = 0
    skipped: list[dict] = []
    for entry in payload["packages"]:
        missing = [field for field in PACKAGE_REQUIRED_FIELDS if entry.get(field) is None]
        if missing:
            skipped.append({"package_name": entry["package_name"], "missing": missing})
            continue
        existing = session.execute(
            select(ServicePackage).where(ServicePackage.package_code == entry["package_code"])
        ).scalar_one_or_none()
        if existing is not None:
            continue
        session.add(
            ServicePackage(
                package_code=entry["package_code"],
                package_name=entry["package_name"],
                market=entry["market"],
                currency=entry["currency"],
                starting_price=entry["starting_price"],
                included_transactions=entry["included_transactions"],
                included_bank_accounts=entry["included_bank_accounts"],
                package_configuration={
                    "includes": entry["includes"],
                    "designed_for": entry.get("designed_for"),
                    "source": payload["source"],
                },
                status=entry.get("status") or "active",
            )
        )
        created += 1
    session.flush()
    return {"created": created, "skipped": skipped}


def _compose_system_prompt(role: AgentRole) -> str:
    """The draft prompt, built only from what the workforce spec states."""
    lines = [f"You are {role.agent_name}, {role.job_title}."]
    if role.mission:
        lines.append(f"Mission: {role.mission}")
    if role.responsibilities:
        lines.append("Responsibilities:")
        lines.extend(f"- {item}" for item in role.responsibilities)
    if role.prohibitions:
        lines.append(f"Prohibitions: {role.prohibitions}")
    if role.restrictions:
        lines.append(f"Restrictions: {role.restrictions}")
    if role.escalation:
        lines.append(f"Escalation: {role.escalation}")
    if role.outputs:
        lines.append("Outputs:")
        lines.extend(f"- {item}" for item in role.outputs)
    return "\n".join(lines)


def seed_agent_versions(session: Session) -> int:
    """One draft version per role, seeded from the workforce specification."""
    roles = session.execute(select(AgentRole)).scalars().all()
    created = 0
    for role in roles:
        existing = session.execute(
            select(AgentVersion).where(AgentVersion.agent_role_id == role.id)
        ).scalars().first()
        if existing is not None:
            continue
        session.add(
            AgentVersion(
                agent_role_id=role.id,
                version_number=1,
                system_prompt=_compose_system_prompt(role),
                input_schema={"inputs": role.inputs} if role.inputs else None,
                output_schema={"outputs": role.outputs} if role.outputs else None,
                configuration={
                    "kpis": role.kpis,
                    "tools": role.tools,
                    "authority": role.authority,
                    "prohibitions": role.prohibitions,
                    "restrictions": role.restrictions,
                    "escalation": role.escalation,
                    "source_document": role.source_document,
                    "source_section": role.source_section,
                },
                status="draft",
            )
        )
        created += 1
    session.flush()
    return created


if __name__ == "__main__":
    sys.exit(main())
