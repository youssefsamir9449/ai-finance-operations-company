"""An agent instance belongs to one client, and concurrent first runs create one.

The runner took the newest instance of a role and ignored ``AgentInstance.client_id``,
so the first client to run a role owned the single instance that every later
client's runs, cost records and traces were attributed to. These tests fail
against that behaviour: two clients would share one instance, and eight
simultaneous first runs would create eight.
"""
from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.agent_runtime.client import ModelResponse
from app.agent_runtime.loader import load_configuration
from app.agent_runtime.models import AgentRun, CostRecord, UsageRecord
from app.agent_runtime.runner import _instance_for, _runtime_instance_name, run_task
from app.core.database import apply_scope, session_factory
from app.modules.agents.models import AgentInstance, AgentPermission, AgentRole, AgentStatus, AgentVersion
from app.modules.tasks.models import Task, TaskStatus

OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["summary"],
    "properties": {"summary": {"type": "string"}},
}

ANSWER = json.dumps({"summary": "statement reconciled"})


class ScriptedClient:
    """A model client that answers from a script, so the runtime is what is tested."""

    model_name = "scripted-model"

    def __init__(self) -> None:
        self.calls: list[list[dict]] = []

    def complete(self, messages, *, tools=None, response_format=None) -> ModelResponse:
        self.calls.append(messages)
        return ModelResponse(content=ANSWER, input_tokens=100, output_tokens=20, model="scripted-model")


@pytest.fixture(scope="module", autouse=True)
def _restore_seeded_agent_state(seeded_agent_state):
    """This module approves a seeded version; the seeded draft state is restored after it."""
    return seeded_agent_state


def _role(db, code: str = "FO-01") -> AgentRole:
    return db.execute(select(AgentRole).where(AgentRole.agent_code == code)).scalar_one()


def _approve(db, role: AgentRole) -> AgentVersion:
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id).order_by(AgentVersion.version_number)
    ).scalars().first()
    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    version.output_schema = OUTPUT_SCHEMA
    version.configuration = {"model_name": "scripted-model", "max_model_calls": 4}
    db.add(AgentPermission(agent_role_id=role.id, permission_code="get_client_profile"))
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


def _run(db, role: AgentRole, client_id) -> AgentRun:
    task = _task(db, client_id)
    result = run_task(db, task_id=task.id, agent_role_id=role.id, client=ScriptedClient())
    assert result.status == "completed", result.error
    return db.get(AgentRun, result.run_id)


def test_each_client_runs_under_an_instance_bound_to_that_client(db, two_clients):
    role = _role(db)
    _approve(db, role)

    run_a = _run(db, role, uuid.UUID(two_clients["a"]))
    run_b = _run(db, role, uuid.UUID(two_clients["b"]))

    assert run_a.agent_instance_id != run_b.agent_instance_id
    for run, label in ((run_a, "a"), (run_b, "b")):
        instance = db.get(AgentInstance, run.agent_instance_id)
        assert instance is not None
        assert instance.client_id == uuid.UUID(two_clients[label])
        usage = db.execute(select(UsageRecord).where(UsageRecord.agent_run_id == run.id)).scalar_one()
        cost = db.execute(
            select(CostRecord).where(CostRecord.usage_record_id == usage.id)
        ).scalar_one()
        # The cost of a run is attributed to the instance that hosted it, and that
        # instance belongs to the client the run was for.
        assert cost.agent_instance_id == run.agent_instance_id
        assert db.get(AgentInstance, cost.agent_instance_id).client_id == uuid.UUID(two_clients[label])


def test_repeated_runs_for_one_client_reuse_its_instance(db, two_clients):
    role = _role(db)
    _approve(db, role)
    client_id = uuid.UUID(two_clients["a"])

    first = _run(db, role, client_id)
    second = _run(db, role, client_id)

    assert first.agent_instance_id == second.agent_instance_id
    instances = db.execute(
        select(func.count())
        .select_from(AgentInstance)
        .where(AgentInstance.agent_role_id == role.id, AgentInstance.client_id == client_id)
    ).scalar_one()
    assert instances == 1


def test_a_corporate_instance_is_not_adopted_for_a_client_run(db, two_clients):
    """An instance with no client belongs to no tenant, so it cannot host one."""
    role = _role(db)
    _approve(db, role)
    corporate = AgentInstance(
        agent_role_id=role.id,
        client_id=None,
        instance_name=f"{role.agent_code} runtime {uuid.uuid4().hex[:6]}",
        status=AgentStatus.ACTIVE,
    )
    db.add(corporate)
    db.flush()

    run = _run(db, role, uuid.UUID(two_clients["a"]))

    assert run.agent_instance_id != corporate.id
    assert db.get(AgentInstance, run.agent_instance_id).client_id == uuid.UUID(two_clients["a"])


def _race(runtime_engine, configuration, client_id, *, corporate: bool, threads: int = 8):
    """Run _instance_for for one tenant from several sessions at the same instant."""
    start = threading.Barrier(threads)
    created: list[uuid.UUID] = []
    failures: list[BaseException] = []

    def attempt() -> None:
        session = session_factory(runtime_engine)()
        try:
            apply_scope(session, client_id, corporate)
            start.wait(timeout=30)
            created.append(_instance_for(session, configuration, client_id))
            session.commit()
        except BaseException as error:  # noqa: BLE001 - reported to the caller
            failures.append(error)
        finally:
            session.close()

    workers = [threading.Thread(target=attempt) for _ in range(threads)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=60)
    return created, failures


def test_concurrent_first_runs_create_one_instance(db, two_clients, runtime_engine):
    role = _role(db)
    _approve(db, role)
    # The worker sessions read the approved version, so it has to be committed.
    db.commit()
    apply_scope(db, None, True)
    configuration = load_configuration(db, role.id)

    # A client tenant and the corporate instance (no client) are both groups of
    # one; the insert has to resolve to a single row either way.
    for client_id, corporate in ((uuid.UUID(two_clients["a"]), False), (None, True)):
        created, failures = _race(runtime_engine, configuration, client_id, corporate=corporate)

        assert failures == []
        assert len(created) == 8
        assert len(set(created)) == 1
        scope = (
            AgentInstance.client_id.is_(None)
            if client_id is None
            else AgentInstance.client_id == client_id
        )
        instances = db.execute(
            select(func.count())
            .select_from(AgentInstance)
            .where(
                AgentInstance.agent_role_id == role.id,
                scope,
                AgentInstance.instance_name == _runtime_instance_name(configuration, client_id),
            )
        ).scalar_one()
        assert instances == 1


def test_the_database_refuses_a_duplicate_instance_name(db, two_clients):
    role = _role(db)
    client_id = uuid.UUID(two_clients["a"])

    def instance(client) -> AgentInstance:
        return AgentInstance(
            agent_role_id=role.id,
            client_id=client,
            instance_name=f"{role.agent_code} named instance",
            status=AgentStatus.ACTIVE,
        )

    db.add(instance(client_id))
    db.flush()
    with pytest.raises(IntegrityError):
        with db.begin_nested():
            db.add(instance(client_id))
            db.flush()

    # A corporate instance is its own group and cannot be duplicated either.
    db.add(instance(None))
    db.flush()
    with pytest.raises(IntegrityError):
        with db.begin_nested():
            db.add(instance(None))
            db.flush()
