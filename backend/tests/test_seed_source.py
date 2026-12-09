"""The registry must match the documents, field for field."""
from __future__ import annotations

import json
import pathlib

import pytest
from sqlalchemy import select

from app.modules.agents.models import AgentRole
from app.modules.approvals.models import ApprovalPolicy
from app.modules.identity.models import Permission
from app.modules.organization.models import Department

DATA = pathlib.Path(__file__).resolve().parent.parent / "app" / "shared" / "seed" / "data"


@pytest.fixture(scope="module")
def source_roles() -> list[dict]:
    return json.loads((DATA / "roles.json").read_text(encoding="utf-8"))


def test_every_source_role_exists_with_its_fields(admin_session, source_roles):
    stored = {
        role.agent_code: role for role in admin_session.execute(select(AgentRole)).scalars()
    }
    assert set(stored) >= {entry["code"] for entry in source_roles}
    for entry in source_roles:
        role = stored[entry["code"]]
        assert role.agent_name == entry["name"], entry["code"]
        assert role.job_title == entry["job_title"], entry["code"]
        assert role.reports_to_label == entry["reports_to"], entry["code"]
        assert role.mission == entry["mission"], entry["code"]
        for field in ("responsibilities", "inputs", "outputs", "tools", "kpis"):
            expected = entry.get(field)
            actual = getattr(role, field)
            assert actual == expected, f"{entry['code']}.{field}"


def test_unstated_fields_stay_null(admin_session, source_roles):
    """Nothing is invented: fields the document omits are NULL in the database."""
    stored = {role.agent_code: role for role in admin_session.execute(select(AgentRole)).scalars()}
    null_tools = [entry for entry in source_roles if entry.get("tools") is None]
    assert null_tools, "the source leaves tools unstated for some roles"
    for entry in null_tools:
        assert stored[entry["code"]].tools is None


def test_departments_match_the_master_blueprint(admin_session):
    codes = {department.department_code for department in admin_session.execute(select(Department)).scalars()}
    assert {"EX", "CG", "CX", "FO", "RC", "TA", "CS"} <= codes


def test_approval_matrix_matches_the_master_blueprint(admin_session):
    source = json.loads((DATA / "approval_matrix.json").read_text(encoding="utf-8"))
    stored = {
        policy.activity: policy
        for policy in admin_session.execute(select(ApprovalPolicy)).scalars()
    }
    assert len(source) == 11
    for row in source:
        policy = stored[row["activity"]]
        assert policy.preparing_agent == row["preparing_agent"]
        assert policy.reviewing_agent == row["reviewing_agent"]
        assert policy.approval_authority == row["approval_authority"]


def test_permission_catalog_size(admin_session):
    permissions = admin_session.execute(select(Permission)).scalars().all()
    assert len(permissions) == 36
    assert {permission.action_category for permission in permissions} == {
        "read",
        "prepare",
        "controlled_write",
        "restricted_action",
    }
