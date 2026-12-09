"""FO-02 canary: the only role that goes live (Founder decision, 2026-12-09).

The canary is proven here end to end on synthetic data:

* version v1.0 is created as a draft, then approved through the approval path
  rather than by editing the row;
* the role is activated and gets one runtime instance;
* its tools are task management only - no financial write, no client access, no
  external action - and the gateway refuses the others;
* a run completes on synthetic data with the scripted model client, within the
  FO-02 budget (0.25 per run, 2 retries, 10 tool calls) and with cost attributed
  per agent, client and model.
"""
from __future__ import annotations

import json
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.agent_runtime.client import ModelResponse
from app.agent_runtime.models import AgentRun, CostRecord, UsageRecord
from app.agent_runtime.runner import run_task
from app.modules.agents.models import AgentPermission, AgentRole, AgentVersion
from app.modules.tasks.models import Task, TaskStatus

CANARY_CONFIGURATION = {
    "model_name": "scripted-model",
    "max_model_calls": 4,
    "max_tool_calls": 10,
    "max_retries": 2,
    "delegation_depth": 0,
    "budget_category": "manager_coordinator",
    "environment": "staging",
}

TASK_MANAGEMENT_TOOLS = ["get_task_status", "update_task_status", "create_exception"]

OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["summary"],
    "properties": {"summary": {"type": "string"}},
}


class ScriptedClient:
    model_name = "scripted-model"

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = 0

    def complete(self, messages, *, tools=None, response_format=None) -> ModelResponse:
        self.calls += 1
        return self._responses.pop(0)


@pytest.fixture(scope="module", autouse=True)
def _restore(seeded_agent_state):
    return seeded_agent_state


def _fresh(db):
    """Drop the test session's transaction so it sees what the API just committed."""
    from app.core.database import apply_scope

    db.commit()
    apply_scope(db, None, True)
    db.expire_all()


def _fo02(db) -> AgentRole:
    return db.execute(select(AgentRole).where(AgentRole.agent_code == "FO-02")).scalar_one()


def test_the_canary_goes_live_through_the_approval_path(
    client, founder_headers, second_founder_headers, db
):
    """Version v1.0 (the seeded draft) is written up here, then approved and
    activated through the API's approval path rather than by editing the row."""
    role = _fo02(db)
    role_id = str(role.id)
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id).order_by(AgentVersion.version_number)
    ).scalars().first()
    version.system_prompt = (
        "You manage finance workflow tasks. Report status; never move money, never read client records."
    )
    version.output_schema = OUTPUT_SCHEMA
    version.configuration = CANARY_CONFIGURATION
    db.commit()
    from app.core.database import apply_scope

    apply_scope(db, None, True)

    # Approval first: without an approved request the version stays a draft.
    request = client.post(
        "/api/v1/approvals",
        headers=founder_headers,
        json={
            "activity": "Agent activation",
            "approval_type": "founder",
            "requested_action": "agent.version.approve",
            "target_type": "agent_version",
            "target_id": str(version.id),
            "risk_level": "security",
        },
    )
    assert request.status_code == 201, request.text
    request_id = request.json()["id"]

    pending = client.post(
        f"/api/v1/agents/{role_id}/versions/{version.id}/approve?approval_request_id={request_id}",
        headers=founder_headers,
    )
    assert pending.status_code in (400, 409), pending.text

    approved_request = client.post(
        f"/api/v1/approvals/{request_id}/approve",
        headers=second_founder_headers,
        json={"decision_reason": "canary activation"},
    )
    assert approved_request.status_code == 200, approved_request.text

    approved = client.post(
        f"/api/v1/agents/{role_id}/versions/{version.id}/approve?approval_request_id={request_id}",
        headers=founder_headers,
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"

    # ACOS-001 Part 4.2 lifecycle: proposed -> development -> testing -> active.
    for status in ("development", "testing", "pilot"):
        step = client.post(
            f"/api/v1/agents/{role_id}/status",
            headers=founder_headers,
            json={"status": status, "reason": "canary readiness"},
        )
        assert step.status_code == 200, step.text

    activated = client.post(f"/api/v1/agents/{role_id}/activate", headers=founder_headers)
    assert activated.status_code == 200, activated.text
    assert activated.json()["status"] == "active"

    instance = client.post(
        "/api/v1/agent-instances",
        headers=founder_headers,
        json={
            "agent_role_id": role_id,
            "agent_version_id": str(version.id),
            "name": "FO-02 canary instance",
        },
    )
    assert instance.status_code == 201, instance.text


def test_the_canary_tools_are_task_management_only(
    client, founder_headers, second_founder_headers, db
):
    """Granting tools to an agent is a restricted action: it needs its own approval."""
    role = _fo02(db)
    request = client.post(
        "/api/v1/approvals",
        headers=founder_headers,
        json={
            "activity": "Agent permissions",
            "approval_type": "founder",
            "requested_action": "agent.permissions.update",
            "target_type": "agent_role",
            "target_id": str(role.id),
            "risk_level": "security",
        },
    )
    assert request.status_code == 201, request.text
    request_id = request.json()["id"]

    unapproved = client.put(
        f"/api/v1/agents/{role.id}/permissions",
        headers=founder_headers,
        json={
            "permissions": [
                {"permission_code": tool, "requires_approval": False}
                for tool in TASK_MANAGEMENT_TOOLS
            ]
        },
    )
    assert unapproved.status_code == 409, unapproved.text

    approved = client.post(
        f"/api/v1/approvals/{request_id}/approve",
        headers=second_founder_headers,
        json={"decision_reason": "canary tool profile"},
    )
    assert approved.status_code == 200, approved.text

    permissions = client.put(
        f"/api/v1/agents/{role.id}/permissions",
        headers=founder_headers,
        json={
            "permissions": [
                {"permission_code": tool, "requires_approval": False}
                for tool in TASK_MANAGEMENT_TOOLS
            ],
            "approval_request_id": request_id,
        },
    )
    assert permissions.status_code == 200, permissions.text
    granted = {row["permission_code"] for row in permissions.json()}
    assert granted == set(TASK_MANAGEMENT_TOOLS)
    for forbidden in ("post_journal", "execute_payment", "get_client_profile", "read_document"):
        assert forbidden not in granted


def test_the_canary_run_completes_on_synthetic_data(client, founder_headers, db, two_clients):
    _fresh(db)
    role = _fo02(db)
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id).order_by(AgentVersion.version_number)
    ).scalars().first()
    assert version.status == "approved"

    task = Task(
        client_id=uuid.UUID(two_clients["a"]),
        task_code=f"CANARY-{uuid.uuid4().hex[:6]}",
        task_type="task_management",
        title="Summarise the open reconciliation tasks",
        status=TaskStatus.PENDING,
    )
    db.add(task)
    db.flush()

    result = run_task(
        db,
        task_id=task.id,
        agent_role_id=role.id,
        client=ScriptedClient(
            [
                ModelResponse(
                    content=None,
                    tool_calls=[{"id": "c1", "name": "get_task_status", "arguments": "{}"}],
                    model="scripted-model",
                    input_tokens=120,
                    output_tokens=40,
                ),
                ModelResponse(
                    content=json.dumps({"summary": "two open tasks, one waiting on the client"}),
                    model="scripted-model",
                    input_tokens=90,
                    output_tokens=30,
                ),
            ]
        ),
    )
    assert result.status == "completed", result.error
    assert result.model_calls == 2
    assert result.tool_calls == 1
    assert result.tool_calls <= 10
    assert result.cost_usd <= Decimal("0.25")

    # Attribution: the cost record names the agent instance, the client and the model.
    run = db.get(AgentRun, result.run_id)
    usage = db.execute(select(UsageRecord).where(UsageRecord.agent_run_id == run.id)).scalar_one()
    cost = db.execute(select(CostRecord).where(CostRecord.usage_record_id == usage.id)).scalar_one()
    assert cost.agent_instance_id == run.agent_instance_id
    assert str(cost.client_id) == two_clients["a"]
    assert cost.model_name == "scripted-model"
    assert run.model_name == "scripted-model"


def test_the_canary_cannot_reach_financial_or_client_tools(db, two_clients):
    """The gateway refuses a tool the canary was never granted."""
    from app.agent_runtime import gateway
    from app.agent_runtime.loader import load_configuration

    _fresh(db)
    role = _fo02(db)
    configuration = load_configuration(db, role.id)
    assert set(configuration.tool_permissions) == set(TASK_MANAGEMENT_TOOLS)
    assert "delegation_depth" in (configuration.extra or {})
    assert configuration.extra["delegation_depth"] == 0

    task = Task(
        client_id=uuid.UUID(two_clients["a"]),
        task_code=f"CANARY-{uuid.uuid4().hex[:6]}",
        task_type="task_management",
        title="Attempt a financial write",
        status=TaskStatus.PENDING,
    )
    db.add(task)
    db.flush()
    context = gateway.ToolContext(
        db=db,
        configuration=configuration,
        task_id=task.id,
        client_id=task.client_id,
        engagement_id=None,
    )
    # The gateway answers a tool the agent was never granted with a structured
    # refusal, whatever the model decided.
    for tool in ("post_journal", "execute_payment", "get_client_profile", "read_document"):
        result = gateway.execute(context, tool, {}, idempotency_key=f"canary-{uuid.uuid4()}")
        assert result.get("error", {}).get("code") == "tool_not_permitted", (tool, result)
