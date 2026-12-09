"""Agent runtime: loader, context, tool gateway, runner, tracing, budget.

The model is a scripted client here: these tests prove the runtime's own
behaviour (which tool is called, what is validated, what is recorded). A real
model call is exercised separately in tests/test_agent_runtime_live.py.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.agent_runtime import gateway
from app.agent_runtime.client import ModelResponse
from app.agent_runtime.loader import load_configuration
from app.agent_runtime.models import AgentRun, CostRecord, UsageRecord
from app.agent_runtime.runner import run_task
from app.core.exceptions import RuleViolation
from app.modules.agents.models import AgentPermission, AgentRole, AgentStatus, AgentVersion
from app.modules.finance.models import JournalDraft
from app.modules.tasks.models import Task, TaskStatus

OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["summary"],
    "properties": {"summary": {"type": "string"}, "total": {"type": "string", "format": "money"}},
}


class ScriptedClient:
    """A model client that answers from a script, so the runtime is what is tested."""

    model_name = "scripted-model"

    def __init__(self, responses: list[ModelResponse]) -> None:
        self._responses = list(responses)
        self.calls: list[list[dict]] = []

    def complete(self, messages, *, tools=None, response_format=None) -> ModelResponse:
        self.calls.append(messages)
        return self._responses.pop(0)


@pytest.fixture(scope="module", autouse=True)
def _restore_seeded_agent_state(seeded_agent_state):
    """This module approves a seeded version; the seeded draft state is restored after it."""
    return seeded_agent_state


def _role(db, code: str = "FO-01") -> AgentRole:
    return db.execute(select(AgentRole).where(AgentRole.agent_code == code)).scalar_one()


def _approve(db, role: AgentRole, tools: tuple[str, ...] = ("get_client_profile",), schema=None) -> AgentVersion:
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id).order_by(AgentVersion.version_number)
    ).scalars().first()
    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    version.output_schema = schema
    version.configuration = {"model_name": "scripted-model", "max_model_calls": 4}
    for tool in tools:
        db.add(AgentPermission(agent_role_id=role.id, permission_code=tool))
    db.flush()
    return version


def _task(db, client_id) -> Task:
    task = Task(
        client_id=client_id,
        task_code=f"T-{uuid.uuid4().hex[:6]}",
        task_type="bank_reconciliation",
        title="Reconcile the March bank statement",
        status=TaskStatus.PENDING,
    )
    db.add(task)
    db.flush()
    return task


def test_loader_refuses_a_draft_version(db):
    role = _role(db)
    with pytest.raises(RuleViolation) as excinfo:
        load_configuration(db, role.id)
    assert "approved" in str(excinfo.value)


def test_loader_refuses_a_suspended_role(db, two_clients):
    role = _role(db)
    _approve(db, role)
    role.role_status = AgentStatus.SUSPENDED
    db.flush()
    try:
        with pytest.raises(RuleViolation) as excinfo:
            load_configuration(db, role.id)
        assert "suspended" in str(excinfo.value)
    finally:
        role.role_status = AgentStatus.PROPOSED
        db.flush()


def test_runner_completes_and_records_usage_cost_and_trace(db, two_clients):
    role = _role(db)
    version = _approve(db, role, schema=OUTPUT_SCHEMA)
    task = _task(db, uuid.UUID(two_clients["a"]))

    scripted = ScriptedClient(
        [
            ModelResponse(
                content=None,
                tool_calls=[{"id": "call-1", "name": "get_client_profile", "arguments": "{}"}],
                input_tokens=120,
                output_tokens=15,
                model="scripted-model",
            ),
            ModelResponse(
                content=json.dumps({"summary": "statement reconciled", "total": "100.0000"}),
                input_tokens=200,
                output_tokens=40,
                model="scripted-model",
            ),
        ]
    )
    result = run_task(db, task_id=task.id, agent_role_id=role.id, client=scripted)

    assert result.status == "completed"
    assert result.output == {"summary": "statement reconciled", "total": "100.0000"}
    assert result.model_calls == 2
    assert result.tool_calls == 1
    assert result.input_tokens == 320
    assert result.output_tokens == 55
    assert result.cost_usd > Decimal("0")

    run = db.get(AgentRun, result.run_id)
    assert run.execution_status == "completed"
    assert run.agent_version_id == version.id
    assert run.trace_reference.startswith("trace-")
    assert run.started_at is not None and run.completed_at is not None

    usage = db.execute(select(UsageRecord).where(UsageRecord.agent_run_id == run.id)).scalar_one()
    assert usage.input_tokens == 320 and usage.tool_calls == 1
    cost = db.execute(select(CostRecord).where(CostRecord.usage_record_id == usage.id)).scalar_one()
    assert cost.provider == "openai" and cost.amount > 0


def test_runner_rejects_output_that_violates_the_schema(db, two_clients):
    role = _role(db)
    _approve(db, role, schema=OUTPUT_SCHEMA)
    task = _task(db, uuid.UUID(two_clients["a"]))

    scripted = ScriptedClient(
        [ModelResponse(content=json.dumps({"total": "10.0000"}), model="scripted-model")]
    )
    result = run_task(db, task_id=task.id, agent_role_id=role.id, client=scripted)

    assert result.status == "failed"
    assert "failed validation" in (result.error or "")


def test_gateway_blocks_a_tool_outside_the_permission_profile(db, two_clients):
    role = _role(db)
    _approve(db, role, tools=("get_client_profile",))
    configuration = load_configuration(db, role.id)
    ctx = gateway.ToolContext(db=db, configuration=configuration, client_id=uuid.UUID(two_clients["a"]))

    result = gateway.execute(ctx, "get_chart_of_accounts", {})
    assert result["error"]["code"] == "tool_not_permitted"


def test_gateway_blocks_restricted_tools(db, two_clients):
    role = _role(db)
    _approve(db, role, tools=("post_journal", "execute_payment"))
    configuration = load_configuration(db, role.id)
    ctx = gateway.ToolContext(db=db, configuration=configuration, client_id=uuid.UUID(two_clients["a"]))

    blocked = gateway.execute(ctx, "post_journal", {})
    assert blocked["error"]["code"] == "restricted_tool_blocked"

    payment = gateway.execute(
        ctx, "execute_payment", {"amount": "100.0000", "currency": "EGP", "beneficiary": "Supplier"}
    )
    assert payment["error"]["code"] == "approval_required"


def test_gateway_rejects_input_that_does_not_match_the_schema(db, two_clients):
    role = _role(db)
    _approve(db, role, tools=("read_document",))
    configuration = load_configuration(db, role.id)
    ctx = gateway.ToolContext(db=db, configuration=configuration, client_id=uuid.UUID(two_clients["a"]))

    result = gateway.execute(ctx, "read_document", {"unexpected": 1})
    assert result["error"]["code"] == "invalid_tool_input"


def test_gateway_is_idempotent(db, two_clients):
    role = _role(db)
    _approve(db, role, tools=("save_journal_draft",))
    configuration = load_configuration(db, role.id)
    client_id = uuid.UUID(two_clients["a"])
    ctx = gateway.ToolContext(db=db, configuration=configuration, client_id=client_id)

    payload = {
        "journal_reference": "JE-IDEM",
        "currency": "EGP",
        "lines": [
            {"account_code": "1000", "debit_amount": "10.0000"},
            {"account_code": "4000", "credit_amount": "10.0000"},
        ],
    }
    first = gateway.execute(ctx, "save_journal_draft", payload, idempotency_key="key-1")
    assert "journal_draft_id" in first
    second = gateway.execute(ctx, "save_journal_draft", payload, idempotency_key="key-1")
    assert second.get("duplicate") is True
    assert second["journal_draft_id"] == first["journal_draft_id"]

    drafts = db.execute(select(JournalDraft).where(JournalDraft.client_id == client_id)).scalars().all()
    assert len(drafts) == 1


def test_gateway_returns_a_business_rule_error_for_an_unbalanced_draft(db, two_clients):
    role = _role(db)
    _approve(db, role, tools=("save_journal_draft",))
    configuration = load_configuration(db, role.id)
    ctx = gateway.ToolContext(db=db, configuration=configuration, client_id=uuid.UUID(two_clients["a"]))

    result = gateway.execute(
        ctx,
        "save_journal_draft",
        {
            "journal_reference": "JE-BAD",
            "currency": "EGP",
            "lines": [
                {"account_code": "1000", "debit_amount": "10.0000"},
                {"account_code": "4000", "credit_amount": "9.0000"},
            ],
        },
    )
    assert result["error"]["code"] == "business_rule_violation"


def test_budget_stops_the_run(db, two_clients, monkeypatch):
    """The budget check reads data now, so this drives the limit instead of
    planting a large cost record: a planted record would sit inside the company
    ceiling for the rest of the session and stop unrelated runs."""
    from app.core.config import settings

    role = _role(db)
    _approve(db, role)
    task = _task(db, uuid.UUID(two_clients["a"]))

    previous = run_task(
        db,
        task_id=task.id,
        agent_role_id=role.id,
        client=ScriptedClient([ModelResponse(content=json.dumps({"summary": "x"}), model="scripted-model")]),
    )
    assert previous.status == "completed"

    # FO-01 has no budget row of its own, so the configured default applies.
    monkeypatch.setattr(settings, "agent_daily_budget_usd", 0.0)
    with pytest.raises(RuleViolation) as excinfo:
        run_task(
            db,
            task_id=task.id,
            agent_role_id=role.id,
            client=ScriptedClient([ModelResponse(content=json.dumps({"summary": "y"}), model="scripted-model")]),
        )
    assert "budget" in str(excinfo.value)


def test_run_endpoint_fails_cleanly_without_a_key(client, founder_headers, db, two_clients, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "openai_api_key", "")
    # FO-01 carries spend from the budget test, so this path uses an agent with no runs.
    role = _role(db, "FO-02")
    _approve(db, role)
    task = _task(db, uuid.UUID(two_clients["a"]))
    db.commit()

    response = client.post(
        f"/api/v1/tasks/{task.id}/run",
        headers=founder_headers,
        json={"agent_role_id": str(role.id)},
    )
    assert response.status_code == 503, response.text
    assert response.json()["error"]["code"] == "UNAVAILABLE"
    assert "OPENAI_API_KEY" in response.json()["error"]["message"]


def test_run_endpoint_refuses_a_draft_version(client, founder_headers, db, two_clients):
    role = _role(db)
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id)
    ).scalars().first()
    version.status = "draft"
    version.approved_at = None
    db.flush()
    task = _task(db, uuid.UUID(two_clients["a"]))
    db.commit()

    response = client.post(
        f"/api/v1/tasks/{task.id}/run",
        headers=founder_headers,
        json={"agent_role_id": str(role.id)},
    )
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "RULE_VIOLATION"
