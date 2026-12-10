"""A budget limit belongs to one tenant; the company ceiling does not.

``agent_spend`` summed cost records by ``AgentRun.agent_role_id`` alone, so one
client's spend throttled every other client's runs of that role at 85 percent and
stopped them at 100. A client could exhaust a limit it had not spent. The limit
is now measured inside the tenant the task belongs to, and the company ceiling
stays company-wide because that is what it is for.

These tests fail against the old measurement: the run for the second client was
refused by the first client's spend.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.agent_runtime.client import ModelResponse
from app.agent_runtime.models import AgentRun, CostRecord, UsageRecord
from app.agent_runtime.runner import run_task
from app.core.database import apply_scope
from app.core.exceptions import RuleViolation
from app.modules.agents.models import AgentInstance, AgentPermission, AgentRole, AgentStatus, AgentVersion
from app.modules.budgets import service as budget_service
from app.modules.tasks.models import Task, TaskStatus

ANSWER = '{"summary": "statement reconciled"}'


class ScriptedClient:
    model_name = "scripted-model"

    def __init__(self) -> None:
        self.calls = 0

    def complete(self, messages, *, tools=None, response_format=None) -> ModelResponse:
        self.calls += 1
        return ModelResponse(content=ANSWER, input_tokens=100, output_tokens=20, model="scripted-model")


@pytest.fixture(scope="module", autouse=True)
def _restore(seeded_agent_state):
    return seeded_agent_state


def _fo02(db) -> AgentRole:
    return db.execute(select(AgentRole).where(AgentRole.agent_code == "FO-02")).scalar_one()


def _approve(db, role: AgentRole) -> AgentVersion:
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id).order_by(AgentVersion.version_number)
    ).scalars().first()
    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    version.configuration = {"model_name": "scripted-model", "max_model_calls": 4}
    version.output_schema = {"type": "object", "properties": {"summary": {"type": "string"}}}
    db.add(AgentPermission(agent_role_id=role.id, permission_code="get_task_status"))
    db.flush()
    return version


def _task(db, client_id: uuid.UUID) -> Task:
    task = Task(
        client_id=client_id,
        task_code=f"T-{uuid.uuid4().hex[:6]}",
        task_type="task_management",
        title="Check the task status",
        status=TaskStatus.PENDING,
    )
    db.add(task)
    db.flush()
    return task


def _spend(db, role: AgentRole, client_id: uuid.UUID, amount: str) -> list:
    """Record a cost for one tenant on one role, the way a finished run does."""
    now = datetime.now(timezone.utc)
    version_id = db.execute(
        select(AgentVersion.id)
        .where(AgentVersion.agent_role_id == role.id)
        .order_by(AgentVersion.version_number)
    ).scalars().first()
    instance = AgentInstance(
        agent_role_id=role.id,
        client_id=client_id,
        instance_name=f"spend fixture {uuid.uuid4().hex[:6]}",
        status=AgentStatus.ACTIVE,
    )
    db.add(instance)
    db.flush()
    task = _task(db, client_id)
    run = AgentRun(
        agent_instance_id=instance.id,
        agent_version_id=version_id,
        agent_role_id=role.id,
        task_id=task.id,
        client_id=client_id,
        model_name="scripted-model",
        execution_status="completed",
    )
    db.add(run)
    db.flush()
    usage = UsageRecord(client_id=client_id, agent_run_id=run.id, model_name="scripted-model", recorded_at=now)
    db.add(usage)
    db.flush()
    cost = CostRecord(
        client_id=client_id,
        agent_instance_id=instance.id,
        cost_category="model_usage",
        provider="openai",
        model_name="scripted-model",
        amount=Decimal(amount),
        currency="USD",
        usage_record_id=usage.id,
        recorded_at=now,
    )
    db.add(cost)
    db.flush()
    return [cost, usage, run, instance, task]


def _forget(db, rows: list) -> None:
    for row in rows:
        db.delete(row)
    db.commit()
    apply_scope(db, None, True)


def test_one_clients_spend_does_not_stop_another_clients_run(db, two_clients):
    role = _fo02(db)
    _approve(db, role)
    # The FO-02 canary budget is 0.50 a day, so 0.50 is its hard stop for client A.
    rows = _spend(db, role, uuid.UUID(two_clients["a"]), "0.50")
    try:
        other = _task(db, uuid.UUID(two_clients["b"]))
        result = run_task(db, task_id=other.id, agent_role_id=role.id, client=ScriptedClient())
        assert result.status == "completed", result.error

        # The tenant that spent it is stopped, so the limit still exists.
        spent = _task(db, uuid.UUID(two_clients["a"]))
        with pytest.raises(RuleViolation) as refused:
            run_task(db, task_id=spent.id, agent_role_id=role.id, client=ScriptedClient())
        assert "FO-02" in str(refused.value.details.get("reasons"))
    finally:
        _forget(db, rows)


def test_the_company_ceiling_still_covers_every_tenant(db, two_clients):
    role = _fo02(db)
    _approve(db, role)
    # The company ceiling is 3.00 a day and it is deliberately not per tenant.
    rows = _spend(db, role, uuid.UUID(two_clients["a"]), "3.00")
    try:
        other = _task(db, uuid.UUID(two_clients["b"]))
        with pytest.raises(RuleViolation) as refused:
            run_task(db, task_id=other.id, agent_role_id=role.id, client=ScriptedClient())
        assert any("company" in reason for reason in refused.value.details["reasons"])
    finally:
        _forget(db, rows)


def test_spend_is_measured_inside_one_tenant(db, two_clients):
    role = _fo02(db)
    day = budget_service.day_start()
    mine, theirs = uuid.UUID(two_clients["a"]), uuid.UUID(two_clients["b"])
    before_mine = budget_service.agent_spend(db, role.id, day, client_id=mine)
    before_theirs = budget_service.agent_spend(db, role.id, day, client_id=theirs)

    rows = _spend(db, role, mine, "0.20")
    try:
        assert budget_service.agent_spend(db, role.id, day, client_id=mine) == before_mine + Decimal("0.20")
        assert budget_service.agent_spend(db, role.id, day, client_id=theirs) == before_theirs
    finally:
        _forget(db, rows)


def test_the_budget_row_reports_the_total_and_the_worst_tenant(client, founder_headers, db, two_clients):
    """The row shows what was spent, and the state of the tenant closest to its limit."""
    role = _fo02(db)
    rows = _spend(db, role, uuid.UUID(two_clients["a"]), "0.50")
    db.commit()
    apply_scope(db, None, True)
    try:
        budgets = {
            row["code"]: row
            for row in client.get("/api/v1/budgets", headers=founder_headers).json()
        }
        assert budgets["FO-02"]["state"] == "hard_stop"
        assert Decimal(budgets["FO-02"]["spend"]["FO-02.daily"]) >= Decimal("0.50")
        assert budgets["company"]["state"] in {"ok", "warn", "throttle", "hard_stop"}
    finally:
        _forget(db, rows)
