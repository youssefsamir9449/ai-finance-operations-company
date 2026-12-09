"""Two claims the blueprint makes about the audit trail, and nothing proved.

ACOS-001 Part 15.4: the agent cannot authorize itself, and an agent's action is
attributed to the agent rather than to the founder who started the workflow. The
append-only property of the table is tested elsewhere; attribution is not, and it
is the claim that decides who is answerable for an action.

The second claim is atomicity: a mutation and the audit row that records it are
one transaction, so a failed mutation cannot leave an audit row saying it
happened. Both are tested here on paths that already exist.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from app.agent_runtime import gateway
from app.agent_runtime.loader import load_configuration
from app.modules.agents.models import AgentPermission, AgentRole, AgentVersion
from app.modules.audit.models import AuditEvent
from app.modules.tasks.models import Task

import pytest


@pytest.fixture(scope="module", autouse=True)
def _restore_seeded_agent_state(seeded_agent_state):
    """This module approves a seeded version; the seeded draft state is restored after it."""
    return seeded_agent_state


def _approved_role(db, tools=("get_client_profile",)) -> AgentRole:
    role = db.execute(select(AgentRole).where(AgentRole.agent_code == "FO-01")).scalar_one()
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id).order_by(AgentVersion.version_number)
    ).scalars().first()
    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    for tool in tools:
        db.add(AgentPermission(agent_role_id=role.id, permission_code=tool))
    db.flush()
    return role


def test_an_agent_tool_call_is_attributed_to_the_agent(db, two_clients):
    """The actor on an agent's audit row is the agent, never the person who started it."""
    role = _approved_role(db)
    configuration = load_configuration(db, role.id)
    ctx = gateway.ToolContext(db=db, configuration=configuration, client_id=uuid.UUID(two_clients["a"]))

    result = gateway.execute(ctx, "get_client_profile", {})
    assert "error" not in result, result

    events = list(
        db.execute(
            select(AuditEvent).where(
                AuditEvent.event_type == "tool.get_client_profile",
                AuditEvent.entity_id == str(role.id),
            )
        ).scalars()
    )
    assert events, "an agent tool call left no audit row"
    event = events[-1]
    # One actor pair, and it is the agent: never the person who started the work.
    assert event.actor_type == "agent_role"
    assert event.actor_id == role.id


def test_a_successful_create_records_its_audit_row(client, founder_headers, two_clients, admin_session):
    from app.core.database import apply_scope

    created = client.post(
        "/api/v1/tasks",
        headers=founder_headers,
        json={"client_id": two_clients["a"], "task_type": "classification", "title": "audited task"},
    )
    assert created.status_code == 201, created.text
    task_id = created.json()["id"]

    apply_scope(admin_session, None, True)
    events = list(
        admin_session.execute(
            select(AuditEvent).where(
                AuditEvent.event_type == "task.created", AuditEvent.entity_id == task_id
            )
        ).scalars()
    )
    assert len(events) == 1


def test_a_failed_create_leaves_neither_the_task_nor_an_audit_row(client, founder_headers, two_clients, admin_session):
    """The mutation fails after the task row is already flushed, so the rollback is what saves it.

    A workflow that exists but has no approved version is refused. If the audit row
    or the task row survived that refusal, the trail would claim work that never
    happened.
    """
    from app.core.database import apply_scope

    title = f"never created {uuid.uuid4().hex[:6]}"
    workflow_code = f"WF-UNAPPROVED-{uuid.uuid4().hex[:6]}"
    definition = client.post(
        "/api/v1/workflows",
        headers=founder_headers,
        json={"workflow_code": workflow_code, "workflow_name": "Unapproved", "status": "draft"},
    )
    assert definition.status_code == 201, definition.text
    definition_id = definition.json()["id"]
    version = client.post(
        f"/api/v1/workflows/{definition_id}/versions",
        headers=founder_headers,
        json={"definition": {"steps": [{"code": "A", "title": "step", "task_type": "classification"}]}},
    )
    assert version.status_code == 201, version.text

    refused = client.post(
        "/api/v1/tasks",
        headers=founder_headers,
        json={
            "client_id": two_clients["a"],
            "task_type": "classification",
            "title": title,
            "workflow_code": workflow_code,
        },
    )
    assert refused.status_code in (409, 422), refused.text

    apply_scope(admin_session, None, True)
    tasks = list(admin_session.execute(select(Task).where(Task.title == title)).scalars())
    assert tasks == [], "the refused task row survived the failure"
    audit_rows = list(
        admin_session.execute(
            select(AuditEvent).where(AuditEvent.summary.ilike(f"%{title}%"))
        ).scalars()
    )
    assert audit_rows == [], "an audit row claimed a task that was never created"
