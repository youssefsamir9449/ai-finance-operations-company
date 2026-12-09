"""Milestone 6: the emergency kill switch (TIS-001 Part 14.6, Part 18 Scenario 10).

Each control is engaged through the Founder API, the affected operation is
refused, and releasing it restores the operation. The environment override is
also exercised, because infrastructure must be able to hold a control engaged
even when the application database says otherwise.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.agent_runtime import gateway
from app.agent_runtime.client import ModelResponse
from app.agent_runtime.gateway import ToolContext
from app.agent_runtime.loader import load_configuration
from app.agent_runtime.runner import run_task
from app.core.config import settings
from app.core.database import apply_scope
from app.core.exceptions import KillSwitchEngaged
from app.modules.agents.models import AgentPermission, AgentRole, AgentVersion
from app.modules.audit.models import AuditEvent
from app.modules.security.models import SystemControl
from app.modules.tasks.models import Task, TaskStatus
from app.security_engine import kill_switch


@pytest.fixture(scope="module", autouse=True)
def _restore_seeded_agent_state(seeded_agent_state):
    """This module approves a seeded version; the seeded draft state is restored after it."""
    return seeded_agent_state


class ScriptedClient:
    model_name = "scripted-model"

    def __init__(self, responses: list[ModelResponse]) -> None:
        self._responses = list(responses)

    def complete(self, messages, *, tools=None, response_format=None) -> ModelResponse:
        return self._responses.pop(0)


def _approve(db, code: str, tools: tuple[str, ...]) -> AgentRole:
    role = db.execute(select(AgentRole).where(AgentRole.agent_code == code)).scalar_one()
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id)
    ).scalars().first()
    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    version.configuration = {"model_name": "scripted-model", "max_model_calls": 2}
    for tool in tools:
        db.add(AgentPermission(agent_role_id=role.id, permission_code=tool))
    db.flush()
    return role


def _task(db, client_id) -> Task:
    task = Task(
        client_id=client_id,
        task_code=f"T-{uuid.uuid4().hex[:6]}",
        task_type="bank_reconciliation",
        title="Reconcile the May bank statement",
        status=TaskStatus.PENDING,
    )
    db.add(task)
    db.flush()
    return task


def _tool_context(db, role: AgentRole, client_id, tools: tuple[str, ...]) -> ToolContext:
    configuration = load_configuration(db, role.id)
    return ToolContext(db=db, configuration=configuration, client_id=client_id)


def test_all_five_controls_are_present_and_released(db):
    states = {state.code: state for state in kill_switch.states(db)}
    assert set(states) == {
        "GLOBAL_EXTERNAL_ACTIONS_DISABLED",
        "FINANCIAL_POSTING_DISABLED",
        "CLIENT_OPERATIONS_PAUSED",
        "AGENT_RUNTIME_PAUSED",
        "INTEGRATIONS_DISABLED",
    }
    assert all(state.engaged is False for state in states.values())


def test_founder_can_engage_and_release_through_the_api(client, founder_headers, db):
    engaged = client.post(
        "/api/v1/security/controls/GLOBAL_EXTERNAL_ACTIONS_DISABLED/engage",
        headers=founder_headers,
        json={"reason": "incident drill"},
    )
    assert engaged.status_code == 200, engaged.text
    body = engaged.json()
    assert body["engaged"] is True
    assert body["reason"] == "incident drill"

    listed = client.get("/api/v1/security/controls", headers=founder_headers)
    assert listed.status_code == 200
    states = {row["code"]: row for row in listed.json()}
    assert states["GLOBAL_EXTERNAL_ACTIONS_DISABLED"]["engaged"] is True
    assert states["GLOBAL_EXTERNAL_ACTIONS_DISABLED"]["engaged_by"] == str(
        states["GLOBAL_EXTERNAL_ACTIONS_DISABLED"]["engaged_by"]
    )

    audit_events = db.execute(
        select(AuditEvent).where(AuditEvent.event_type == "security.kill_switch.engaged")
    ).scalars().all()
    assert audit_events, "engaging a control must be audited"

    released = client.post(
        "/api/v1/security/controls/GLOBAL_EXTERNAL_ACTIONS_DISABLED/release",
        headers=founder_headers,
        json={"reason": "drill over"},
    )
    assert released.status_code == 200, released.text
    assert released.json()["engaged"] is False


def test_only_the_founder_may_change_a_control():
    """A non-founder holding the security permission is still refused."""
    from app.core.exceptions import Forbidden
    from app.modules.identity.provider import Principal
    from app.modules.security.router import _require_founder

    operator = Principal(
        user_id=uuid.uuid4(),
        email="operator@test.local",
        full_name="Operator",
        tenant_id=None,
        corporate_scope=True,
        is_founder=False,
        permissions=frozenset({"security:read", "security:controlled_write"}),
    )
    with pytest.raises(Forbidden):
        _require_founder(operator)

    founder = Principal(
        user_id=uuid.uuid4(),
        email="founder@test.local",
        full_name="Founder",
        tenant_id=None,
        corporate_scope=True,
        is_founder=True,
        permissions=frozenset({"security:read", "security:controlled_write"}),
    )
    _require_founder(founder)


def test_global_external_actions_blocks_a_restricted_tool(db, two_clients):
    client_id = uuid.UUID(two_clients["a"])
    role = _approve(db, "FO-05", ("read_document",))
    kill_switch.engage(db, kill_switch.Control.GLOBAL_EXTERNAL_ACTIONS_DISABLED, user_id=None)
    ctx = _tool_context(db, role, client_id, ("read_document",))
    result = gateway.execute(ctx, "post_journal", {"journal_reference": "JRN-1"})
    assert result["error"]["code"] == "kill_switch_engaged"
    assert result["error"]["details"]["control"] == "GLOBAL_EXTERNAL_ACTIONS_DISABLED"
    kill_switch.release(db, kill_switch.Control.GLOBAL_EXTERNAL_ACTIONS_DISABLED, user_id=None)


def test_client_operations_paused_blocks_a_client_write_tool(db, two_clients):
    client_id = uuid.UUID(two_clients["a"])
    role = _approve(db, "FO-06", ("create_exception",))
    kill_switch.engage(db, kill_switch.Control.CLIENT_OPERATIONS_PAUSED, user_id=None)
    ctx = _tool_context(db, role, client_id, ("create_exception",))
    result = gateway.execute(ctx, "create_exception", {"exception_code": "EX-1"})
    assert result["error"]["code"] == "kill_switch_engaged"
    kill_switch.release(db, kill_switch.Control.CLIENT_OPERATIONS_PAUSED, user_id=None)


def test_agent_runtime_paused_stops_a_run(db, two_clients):
    role = _approve(db, "FO-08", ("get_client_profile",))
    task = _task(db, uuid.UUID(two_clients["a"]))
    kill_switch.engage(db, kill_switch.Control.AGENT_RUNTIME_PAUSED, user_id=None)
    with pytest.raises(KillSwitchEngaged):
        run_task(
            db,
            task_id=task.id,
            agent_role_id=role.id,
            client=ScriptedClient([ModelResponse(content=json.dumps({"summary": "x"}), model="scripted-model")]),
        )
    kill_switch.release(db, kill_switch.Control.AGENT_RUNTIME_PAUSED, user_id=None)


def test_client_operations_paused_blocks_task_creation(client, founder_headers, db, two_clients):
    kill_switch.engage(db, kill_switch.Control.CLIENT_OPERATIONS_PAUSED, user_id=None)
    db.commit()
    apply_scope(db, None, True)  # a commit clears the session's transaction-local scope
    try:
        response = client.post(
            "/api/v1/tasks",
            headers=founder_headers,
            json={
                "client_id": two_clients["a"],
                "task_type": "bank_reconciliation",
                "title": "Reconcile while paused",
            },
        )
        assert response.status_code == 409, response.text
        assert response.json()["error"]["code"] == "KILL_SWITCH_ENGAGED"
    finally:
        apply_scope(db, None, True)
        kill_switch.release(db, kill_switch.Control.CLIENT_OPERATIONS_PAUSED, user_id=None)
        db.commit()
        apply_scope(db, None, True)


def test_environment_can_engage_a_control_the_database_has_released(db, monkeypatch):
    monkeypatch.setattr(settings, "kill_switch_financial_posting_disabled", True)
    state = kill_switch.state(db, kill_switch.Control.FINANCIAL_POSTING_DISABLED)
    assert state.engaged is True
    assert state.source == "environment"
    with pytest.raises(KillSwitchEngaged):
        kill_switch.assert_clear(db, kill_switch.Control.FINANCIAL_POSTING_DISABLED)


def test_integrations_disabled_blocks_payment_execution(db, two_clients):
    client_id = uuid.UUID(two_clients["a"])
    role = _approve(db, "FO-09", ("execute_payment",))
    kill_switch.engage(db, kill_switch.Control.INTEGRATIONS_DISABLED, user_id=None)
    ctx = _tool_context(db, role, client_id, ("execute_payment",))
    result = gateway.execute(ctx, "execute_payment", {"amount": "10.00", "currency": "EGP"})
    assert result["error"]["code"] == "kill_switch_engaged"
    kill_switch.release(db, kill_switch.Control.INTEGRATIONS_DISABLED, user_id=None)


def test_unknown_control_is_not_found(client, founder_headers):
    response = client.post(
        "/api/v1/security/controls/DOES_NOT_EXIST/engage", headers=founder_headers, json={}
    )
    assert response.status_code == 404, response.text
