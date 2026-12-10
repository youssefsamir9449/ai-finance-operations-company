"""Workflow engine behaviour (TIS-001 Part 12).

Five behaviours are proved here: a multi-step workflow runs end to end in
dependency order, a failed step is retried under the stated policy, an
interrupted run resumes where it stopped, a duplicate delivery does not
execute a step twice, and a task type with no registered executor fails closed
rather than reporting a success it did not earn (finding F-08, remediation R1).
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
from app.workflow_engine.retry import (
    FailureCategory,
    InvalidInput,
    MissingExecutor,
    StepError,
    TransientError,
    decide,
)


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


def test_executor_lookup_fails_closed_and_the_failure_is_non_retryable():
    """The typed error names the task type, and the policy refuses to retry it."""
    task_type = f"nobody{uuid.uuid4().hex[:8]}"

    with pytest.raises(MissingExecutor) as raised:
        engine.executor_for(task_type)

    error = raised.value
    assert isinstance(error, StepError), "advance() handles failures through StepError"
    assert error.task_type == task_type
    assert task_type in error.message
    assert error.category is FailureCategory.UNREGISTERED_EXECUTOR
    assert decide(error.category, 1).retry is False, "a missing executor must never be retried"
    assert decide(error.category, 1).delay_seconds == 0


def test_a_task_type_with_no_executor_fails_the_step_and_the_run(db):
    """R1: the guard leaves the step failed and the run failed, with no retry.

    The step used to resolve to a placeholder answering ``{"status": "ok"}``, so
    ``advance()`` completed the step and then the run for a workflow that did no
    work. What has to be true now: the failure is on the step, on the task and on
    the run, it names the task type, it reaches the event history and the outbox,
    and nothing schedules another attempt.
    """
    task_type = f"unregistered{uuid.uuid4().hex[:8]}"
    assert task_type not in engine.EXECUTORS

    version = _version(db, _chain(task_type))
    run = engine.start_run(db, version=version, client_id=None)
    run = engine.advance(db, run.id)
    _commit(db)

    steps = list(
        db.execute(
            select(engine.WorkflowStep)
            .where(engine.WorkflowStep.workflow_run_id == run.id)
            .order_by(engine.WorkflowStep.sequence_number)
        ).scalars()
    )
    first = steps[0]
    assert first.status is StepStatus.FAILED
    assert first.attempt_count == 1, "a missing executor must not be attempted again"
    assert first.failure_category == FailureCategory.UNREGISTERED_EXECUTOR.value
    assert task_type in (first.failure_reason or "")

    assert run.status is RunStatus.FAILED, "an unregistered step must not leave the run running"
    assert task_type in (run.failure_reason or "")
    assert {step.status for step in steps} == {StepStatus.FAILED, StepStatus.PENDING}
    assert run.id not in engine.due_retries(db), "the failure must not be requeued"

    task = db.get(Task, first.task_id)
    assert task.status is TaskStatus.FAILED
    assert task_type in (task.failure_reason or "")

    events = list(
        db.execute(select(TaskEvent).where(TaskEvent.task_id == task.id)).scalars()
    )
    failed = [event for event in events if event.event_type == "failed"]
    assert len(failed) == 1, "the failure must appear once in the task's history"
    assert failed[0].event_data["task_type"] == task_type
    assert failed[0].event_data["category"] == FailureCategory.UNREGISTERED_EXECUTOR.value
    assert failed[0].new_status == TaskStatus.FAILED.value

    emitted = [
        row.event_type
        for row in db.execute(
            select(OutboxEvent).where(OutboxEvent.aggregate_id == run.id)
        ).scalars()
    ]
    assert "workflow.run.failed" in emitted
    assert "workflow.run.completed" not in emitted


def test_the_same_workflow_completes_once_an_executor_is_registered(db):
    """The guard keys on registration, not on the workflow definition."""
    task_type = f"late{uuid.uuid4().hex[:8]}"
    calls: list[str] = []

    def executor(context):
        calls.append(context.step.step_code)
        return {"step": context.step.step_code}

    version = _version(db, [{"code": "A", "title": "Post journal", "task_type": task_type}])
    failed = engine.start_run(db, version=version, client_id=None)
    failed = engine.advance(db, failed.id)
    _commit(db)
    assert failed.status is RunStatus.FAILED
    assert calls == []

    engine.register_executor(task_type, executor)
    completed = engine.start_run(db, version=version, client_id=None)
    completed = engine.advance(db, completed.id)
    _commit(db)

    assert calls == ["A"]
    assert completed.status is RunStatus.COMPLETED


def test_workflow_runs_can_be_listed_for_the_monitor(
    client, founder_headers, two_clients
):
    """TIS-001 F-06: the monitor lists runs, newest first, tenant-scoped."""
    definition = client.post(
        "/api/v1/workflows",
        headers=founder_headers,
        json={"workflow_code": f"WF-{uuid.uuid4().hex[:6]}", "workflow_name": "Month end",
              "status": "draft"},
    )
    assert definition.status_code == 201, definition.text
    definition_id = definition.json()["id"]
    version = client.post(
        f"/api/v1/workflows/{definition_id}/versions",
        headers=founder_headers,
        json={"definition": {"steps": [{"code": "A", "title": "Collect data",
                                       "task_type": f"t{uuid.uuid4().hex[:8]}"}]}},
    )
    assert version.status_code == 201, version.text

    activated = client.post(
        f"/api/v1/workflows/{definition_id}/activate", headers=founder_headers
    )
    assert activated.status_code == 200, activated.text

    created = client.post(
        "/api/v1/workflow-runs",
        headers=founder_headers,
        json={"workflow_definition_id": definition_id, "client_id": two_clients["a"]},
    )
    assert created.status_code == 201, created.text

    listed = client.get(
        f"/api/v1/workflow-runs?workflow_definition_id={definition_id}", headers=founder_headers
    )
    assert listed.status_code == 200, listed.text
    rows = listed.json()
    assert [row["id"] for row in rows] == [created.json()["id"]]
    assert rows[0]["status"] == created.json()["status"]

    filtered = client.get("/api/v1/workflow-runs?status=cancelled", headers=founder_headers)
    assert filtered.status_code == 200, filtered.text
    assert filtered.json() == []


def test_a_run_can_be_paused_resumed_and_cancelled_from_the_api(
    client, founder_headers, client_user, two_clients
):
    """F-06's run controls: the three transitions the monitor offers, and the guard.

    The screen offers pause on a run that is moving, resume on a paused one and
    cancel on anything unfinished; these are the routes behind those buttons.
    """
    definition = client.post(
        "/api/v1/workflows",
        headers=founder_headers,
        json={"workflow_code": f"WF-{uuid.uuid4().hex[:6]}", "workflow_name": "Pause proof",
              "status": "draft"},
    )
    assert definition.status_code == 201, definition.text
    definition_id = definition.json()["id"]
    version = client.post(
        f"/api/v1/workflows/{definition_id}/versions",
        headers=founder_headers,
        json={"definition": {"steps": [{"code": "A", "title": "Collect data",
                                       "task_type": f"t{uuid.uuid4().hex[:8]}"}]}},
    )
    assert version.status_code == 201, version.text
    assert client.post(
        f"/api/v1/workflows/{definition_id}/activate", headers=founder_headers
    ).status_code == 200

    created = client.post(
        "/api/v1/workflow-runs",
        headers=founder_headers,
        json={"workflow_definition_id": definition_id, "client_id": two_clients["a"]},
    )
    assert created.status_code == 201, created.text
    run_id = created.json()["id"]
    assert created.json()["status"] == "running"

    # A client-portal user holds no workflow:controlled_write permission.
    refused = client.post(f"/api/v1/workflow-runs/{run_id}/pause", headers=client_user["headers"])
    assert refused.status_code == 403, refused.text
    still_running = client.get(f"/api/v1/workflow-runs/{run_id}", headers=founder_headers)
    assert still_running.json()["status"] == "running", "a refused pause must not change the run"

    paused = client.post(f"/api/v1/workflow-runs/{run_id}/pause", headers=founder_headers)
    assert paused.status_code == 200, paused.text
    assert paused.json()["status"] == "paused"

    resumed = client.post(f"/api/v1/workflow-runs/{run_id}/resume", headers=founder_headers)
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["status"] == "running"

    cancelled = client.post(f"/api/v1/workflow-runs/{run_id}/cancel", headers=founder_headers)
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"

    # A finished run accepts none of them: the screen shows no buttons for it.
    for action in ("pause", "resume", "cancel"):
        late = client.post(f"/api/v1/workflow-runs/{run_id}/{action}", headers=founder_headers)
        assert late.status_code == 409, f"{action} on a cancelled run: {late.status_code} {late.text}"
