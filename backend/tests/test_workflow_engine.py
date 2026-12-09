"""Workflow engine behaviour (TIS-001 Part 12).

Four behaviours are proved here: a multi-step workflow runs end to end in
dependency order, a failed step is retried under the stated policy, an
interrupted run resumes where it stopped, and a duplicate delivery does not
execute a step twice.
"""
from __future__ import annotations

import uuid
from datetime import timedelta

from sqlalchemy import select

import pytest

from app.core.database import apply_scope, utcnow
from app.modules.tasks.models import Task, TaskEvent, TaskStatus
from app.modules.workflows.models import RunStatus, StepStatus, WorkflowDefinition, WorkflowVersion
from app.workflow_engine import engine
from app.workflow_engine.outbox import OutboxEvent
from app.workflow_engine.retry import InvalidInput, TransientError


@pytest.fixture()
def db(admin_session):
    """A session with the corporate scope re-applied (RLS is FORCEd)."""
    apply_scope(admin_session, None, True)
    yield admin_session
    apply_scope(admin_session, None, True)


def _commit(db) -> None:
    db.commit()
    apply_scope(db, None, True)


def _task_type() -> str:
    return f"t{uuid.uuid4().hex[:8]}"


def _version(db, steps: list[dict]) -> WorkflowVersion:
    code = f"WF{uuid.uuid4().hex[:8].upper()}"
    definition = WorkflowDefinition(workflow_code=code, workflow_name="Engine test workflow")
    db.add(definition)
    db.flush()
    version = WorkflowVersion(
        workflow_definition_id=definition.id,
        version_number=1,
        definition={"workflow_code": code, "steps": steps},
        approved_at=utcnow(),
    )
    db.add(version)
    db.flush()
    return version


def _chain(task_type: str) -> list[dict]:
    return [
        {"code": "A", "title": "Collect data", "task_type": task_type},
        {"code": "B", "title": "Prepare statement", "task_type": task_type, "depends_on": ["A"]},
        {"code": "C", "title": "Review", "task_type": task_type, "depends_on": ["B"]},
    ]


def test_multi_step_workflow_runs_end_to_end(db):
    calls: list[str] = []
    task_type = _task_type()

    def executor(context):
        calls.append(context.step.step_code)
        return {"step": context.step.step_code}

    engine.register_executor(task_type, executor)
    version = _version(db, _chain(task_type))
    run = engine.start_run(db, version=version, client_id=None)
    run = engine.advance(db, run.id)
    _commit(db)

    assert calls == ["A", "B", "C"]
    assert run.status is RunStatus.COMPLETED
    tasks = list(
        db.execute(select(Task).where(Task.workflow_run_id == run.id).order_by(Task.task_code)).scalars()
    )
    assert len(tasks) == 3
    assert {task.status for task in tasks} == {TaskStatus.COMPLETED}

    events = list(
        db.execute(select(TaskEvent).where(TaskEvent.task_id == tasks[0].id)).scalars()
    )
    event_types = {event.event_type for event in events}
    assert {"created", "started", "completed"} <= event_types
    assert all(event.previous_status or event.new_status for event in events)

    emitted = list(
        db.execute(select(OutboxEvent).where(OutboxEvent.aggregate_id == run.id)).scalars()
    )
    assert emitted, "every transition must also write an outbox row"


def test_failed_step_retries_under_the_stated_policy(db):
    attempts: list[int] = []
    task_type = _task_type()

    def flaky(context):
        attempts.append(context.attempt)
        if len(attempts) == 1:
            raise TransientError("temporary network failure")
        return {"attempt": context.attempt}

    engine.register_executor(task_type, flaky)
    version = _version(db, [{"code": "A", "title": "Fetch bank feed", "task_type": task_type}])
    run = engine.start_run(db, version=version, client_id=None)

    run = engine.advance(db, run.id)
    _commit(db)
    step = db.execute(
        select(engine.WorkflowStep).where(engine.WorkflowStep.workflow_run_id == run.id)
    ).scalars().one()
    assert step.status is StepStatus.RETRY_SCHEDULED
    assert step.attempt_count == 1
    assert step.failure_category == "temporary_network"
    assert step.next_attempt_at is not None
    assert run.status is RunStatus.RUNNING

    run = engine.advance(db, run.id, now=step.next_attempt_at + timedelta(seconds=1))
    _commit(db)

    assert attempts == [1, 2]
    assert step.status is StepStatus.COMPLETED
    assert step.attempt_count == 2
    assert run.status is RunStatus.COMPLETED


def test_non_retryable_failure_stops_the_run(db):
    task_type = _task_type()

    def broken(context):
        raise InvalidInput("the source document has no period")

    engine.register_executor(task_type, broken)
    version = _version(db, [{"code": "A", "title": "Parse document", "task_type": task_type}])
    run = engine.start_run(db, version=version, client_id=None)
    run = engine.advance(db, run.id)
    _commit(db)

    step = db.execute(
        select(engine.WorkflowStep).where(engine.WorkflowStep.workflow_run_id == run.id)
    ).scalars().one()
    assert step.status is StepStatus.FAILED
    assert step.attempt_count == 1
    assert run.status is RunStatus.FAILED
    assert "no period" in run.failure_reason


def test_interrupted_run_resumes_where_it_stopped(db):
    calls: list[str] = []
    task_type = _task_type()

    def executor(context):
        calls.append(context.step.step_code)
        return {"step": context.step.step_code}

    engine.register_executor(task_type, executor)
    version = _version(db, _chain(task_type)[:2])
    run = engine.start_run(db, version=version, client_id=None)

    # A worker takes the lease and dies while step A is in progress.
    assert engine.claim_run(db, run.id, worker_id="worker-1", lease_seconds=1)
    step_a = db.execute(
        select(engine.WorkflowStep).where(
            engine.WorkflowStep.workflow_run_id == run.id,
            engine.WorkflowStep.step_code == "A",
        )
    ).scalars().one()
    step_a.status = StepStatus.IN_PROGRESS
    step_a.attempt_count = 1
    _commit(db)

    interrupted = engine.interrupt_expired(db, now=utcnow() + timedelta(seconds=10))
    _commit(db)
    assert interrupted == 1
    db.refresh(run)
    assert run.status is RunStatus.INTERRUPTED
    db.refresh(step_a)
    assert step_a.status is StepStatus.INTERRUPTED

    engine.resume_run(db, run)
    _commit(db)
    run = engine.advance(db, run.id)
    _commit(db)

    assert calls == ["A", "B"]
    assert run.status is RunStatus.COMPLETED


def test_duplicate_delivery_does_not_execute_twice(db):
    calls: list[str] = []
    task_type = _task_type()

    def executor(context):
        calls.append(context.step.step_code)
        return {"step": context.step.step_code}

    engine.register_executor(task_type, executor)
    version = _version(db, [{"code": "A", "title": "Post journal", "task_type": task_type}])
    run = engine.start_run(db, version=version, client_id=None)

    assert engine.claim_run(db, run.id, worker_id="worker-1")
    assert not engine.claim_run(db, run.id, worker_id="worker-2"), "a live lease must exclude a second worker"

    run = engine.advance(db, run.id, worker_id="worker-1", already_claimed=True)
    _commit(db)
    assert calls == ["A"]
    assert run.status is RunStatus.COMPLETED

    # The same job delivered a second time must be a no-op.
    run = engine.advance(db, run.id, worker_id="worker-2")
    _commit(db)
    assert calls == ["A"]
    assert run.status is RunStatus.COMPLETED
