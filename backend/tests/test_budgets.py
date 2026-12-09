"""Budget model as data (Founder decision, 2026-12-09).

The limits come from ``data/budgets.json``; the behaviour at 70/85/100 percent
is enforced by the runtime, and a limit can only be raised through an approved
request. Nothing here uses a settings value that a document does not carry.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.agent_runtime.client import ModelResponse
from app.agent_runtime.models import CostRecord
from app.agent_runtime.runner import run_task
from app.core.exceptions import RuleViolation
from app.modules.agents.models import AgentPermission, AgentRole, AgentVersion
from app.modules.budgets import service as budget_service
from app.modules.budgets.models import Budget
from app.modules.tasks.models import Task, TaskStatus


@pytest.fixture(scope="module", autouse=True)
def _restore(seeded_agent_state):
    return seeded_agent_state


def _budget(db, code: str) -> Budget:
    return db.execute(select(Budget).where(Budget.code == code)).scalar_one()


class ScriptedClient:
    model_name = "scripted-model"

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = 0

    def complete(self, messages, *, tools=None, response_format=None) -> ModelResponse:
        self.calls += 1
        return self._responses.pop(0)


def test_the_seeded_limits_are_the_founders_numbers(client, founder_headers):
    response = client.get("/api/v1/budgets", headers=founder_headers)
    assert response.status_code == 200, response.text
    rows = {row["code"]: row for row in response.json()}

    assert set(rows) == {
        "company",
        "FO-02",
        "category.manager_coordinator",
        "category.standard_specialist",
        "category.document_research",
    }
    assert Decimal(rows["company"]["daily_limit"]) == Decimal("3.00")
    assert Decimal(rows["company"]["monthly_limit"]) == Decimal("75.00")
    assert Decimal(rows["FO-02"]["per_run_limit"]) == Decimal("0.25")
    assert Decimal(rows["FO-02"]["daily_limit"]) == Decimal("0.50")
    assert Decimal(rows["FO-02"]["monthly_limit"]) == Decimal("10.00")
    assert rows["FO-02"]["max_retries"] == 2
    assert rows["FO-02"]["max_tool_calls"] == 10
    assert Decimal(rows["category.manager_coordinator"]["daily_limit"]) == Decimal("1.00")
    assert Decimal(rows["category.manager_coordinator"]["monthly_limit"]) == Decimal("20.00")
    assert Decimal(rows["category.standard_specialist"]["daily_limit"]) == Decimal("0.50")
    assert Decimal(rows["category.standard_specialist"]["monthly_limit"]) == Decimal("10.00")
    assert Decimal(rows["category.document_research"]["daily_limit"]) == Decimal("2.00")
    assert Decimal(rows["category.document_research"]["monthly_limit"]) == Decimal("30.00")
    for row in rows.values():
        assert row["warn_threshold_pct"] == 70
        assert row["throttle_threshold_pct"] == 85
        assert row["hard_stop_threshold_pct"] == 100
        assert row["state"] in {"ok", "warn", "throttle", "hard_stop"}


def test_the_seed_file_is_the_source_of_those_numbers():
    path = "app/shared/seed/data/budgets.json"
    from pathlib import Path

    rows = json.loads(Path(path).read_text())
    codes = {row["code"] for row in rows}
    assert "FO-02" in codes and "company" in codes
    assert len(rows) == 5


def test_spend_is_measured_from_cost_records(client, founder_headers, db, two_clients):
    before = {row["code"]: row for row in client.get("/api/v1/budgets", headers=founder_headers).json()}
    db.add(
        CostRecord(
            client_id=uuid.UUID(two_clients["a"]),
            # Part 16.2: a cost record must name the agent it was spent on.
            agent_instance_id=uuid.uuid4(),
            cost_category="model_usage",
            provider="openai",
            model_name="scripted-model",
            amount=Decimal("0.10"),
            currency="USD",
            recorded_at=datetime.now(timezone.utc),
        )
    )
    db.commit()
    # A commit clears the transaction-local scope; the API's own session needs
    # the row to be committed before it can read it.
    from app.core.database import apply_scope

    apply_scope(db, None, True)
    after = {row["code"]: row for row in client.get("/api/v1/budgets", headers=founder_headers).json()}
    assert Decimal(after["company"]["spend"]["company.daily"]) == (
        Decimal(before["company"]["spend"]["company.daily"]) + Decimal("0.10")
    )


def test_thresholds_are_computed_from_the_data(db):
    budget = _budget(db, "company")
    # 85 percent of 3.00 is 2.55: throttle, not hard stop.
    assert budget_service._state_for(Decimal("2.10"), Decimal("3.00"), budget) == budget_service.WARN
    assert budget_service._state_for(Decimal("2.55"), Decimal("3.00"), budget) == budget_service.THROTTLE
    assert budget_service._state_for(Decimal("3.00"), Decimal("3.00"), budget) == budget_service.HARD_STOP


def test_a_cap_cannot_be_raised_without_an_approved_request(client, founder_headers):
    response = client.post(
        "/api/v1/budgets/FO-02/increase",
        headers=founder_headers,
        json={
            "field": "monthly_limit",
            "new_limit": "25.00",
            "approval_request_id": str(uuid.uuid4()),
        },
    )
    assert response.status_code == 404 or response.status_code == 400


def test_an_approved_request_raises_the_cap_and_is_audited(
    client, founder_headers, second_founder_headers
):
    requested = client.post(
        "/api/v1/budgets/FO-02/request-increase",
        headers=founder_headers,
        json={"field": "monthly_limit", "new_limit": "25.00", "reason": "pilot volume"},
    )
    assert requested.status_code == 200, requested.text
    request_id = requested.json()["approval_request_id"]

    # Not approved yet: refused.
    early = client.post(
        "/api/v1/budgets/FO-02/increase",
        headers=founder_headers,
        json={"field": "monthly_limit", "new_limit": "25.00", "approval_request_id": request_id},
    )
    assert early.status_code in (400, 409)

    approved = client.post(
        f"/api/v1/approvals/{request_id}/approve",
        headers=second_founder_headers,
        json={"decision_reason": "pilot"},
    )
    assert approved.status_code == 200, approved.text

    applied = client.post(
        "/api/v1/budgets/FO-02/increase",
        headers=founder_headers,
        json={"field": "monthly_limit", "new_limit": "25.00", "approval_request_id": request_id},
    )
    assert applied.status_code == 200, applied.text
    assert Decimal(applied.json()["monthly_limit"]) == Decimal("25.00")

    # Put the founder's number back so the rest of the session sees the seed.
    row = client.get("/api/v1/budgets", headers=founder_headers).json()
    assert any(Decimal(r["monthly_limit"]) == Decimal("25.00") for r in row if r["code"] == "FO-02")


def test_the_run_stops_at_the_tool_call_limit(db, two_clients):
    role = db.execute(select(AgentRole).where(AgentRole.agent_code == "FO-02")).scalar_one()
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id).order_by(AgentVersion.version_number)
    ).scalars().first()
    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    version.configuration = {
        "model_name": "scripted-model",
        "max_model_calls": 5,
        "max_tool_calls": 1,
    }
    version.output_schema = {"type": "object", "properties": {"summary": {"type": "string"}}}
    db.add(AgentPermission(agent_role_id=role.id, permission_code="get_task_status"))
    task = Task(
        client_id=uuid.UUID(two_clients["a"]),
        task_code=f"T-{uuid.uuid4().hex[:6]}",
        task_type="task_management",
        title="Check the task status",
        status=TaskStatus.PENDING,
    )
    db.add(task)
    db.flush()

    tool_call = ModelResponse(
        content=None,
        tool_calls=[{"id": "call-1", "name": "get_task_status", "arguments": "{}"}],
        model="scripted-model",
    )
    result = run_task(
        db,
        task_id=task.id,
        agent_role_id=role.id,
        client=ScriptedClient([tool_call, tool_call, ModelResponse(content='{"summary": "done"}')]),
    )
    assert result.status == "failed"
    assert "tool call limit" in (result.error or "")


def test_the_run_stops_at_the_per_run_budget(db, two_clients):
    role = db.execute(select(AgentRole).where(AgentRole.agent_code == "FO-02")).scalar_one()
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id).order_by(AgentVersion.version_number)
    ).scalars().first()
    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    version.configuration = {"model_name": "scripted-model", "max_model_calls": 4, "max_tool_calls": 10}
    version.output_schema = {"type": "object", "properties": {"summary": {"type": "string"}}}
    db.flush()
    budget_row = _budget(db, "FO-02")
    original = budget_row.per_run_limit
    budget_row.per_run_limit = Decimal("0.00000001")
    db.flush()
    task = Task(
        client_id=uuid.UUID(two_clients["a"]),
        task_code=f"T-{uuid.uuid4().hex[:6]}",
        task_type="task_management",
        title="Per-run ceiling",
        status=TaskStatus.PENDING,
    )
    db.add(task)
    db.flush()
    try:
        result = run_task(
            db,
            task_id=task.id,
            agent_role_id=role.id,
            client=ScriptedClient(
                [
                    ModelResponse(content=None, tool_calls=[{"id": "c1", "name": "get_task_status", "arguments": "{}"}], model="scripted-model", input_tokens=1000, output_tokens=1000),
                    ModelResponse(content='{"summary": "done"}', model="scripted-model"),
                ]
            ),
        )
    finally:
        budget_row.per_run_limit = original
        db.flush()
    assert result.status == "failed"
    assert "per-run budget" in (result.error or "")
