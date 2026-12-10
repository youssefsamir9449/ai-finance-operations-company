"""Durable event handling: publish, then consume idempotently (TIS-001 Part 12.3).

The outbox already wrote rows in the same transaction as the business change. What
was missing was anything that delivered them, and anything that processed what was
delivered: rows could sit pending forever and the queue had no subscriber.

These tests drive the real publisher, the real consumer and the real workflow
engine, with the in-process queue standing in for Redis.
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from app.core.database import apply_scope, utcnow
from app.modules.workflows.models import (
    RunStatus,
    StepStatus,
    WorkflowDefinition,
    WorkflowRun,
    WorkflowStep,
    WorkflowVersion,
)
from app.workflow_engine import consumer, engine, publisher
from app.workflow_engine.outbox import ConsumedEvent, OutboxEvent, OutboxStatus
from app.workflow_engine.queue import InlineQueue, set_queue
from app.workflow_engine.retry import FailureCategory, StepError, TransientError
from app.workflow_engine.worker import run_once


@pytest.fixture()
def queue():
    queue = InlineQueue()
    set_queue(queue)
    yield queue
    set_queue(None)


def _commit(db) -> None:
    db.commit()
    apply_scope(db, None, True)


def _version(db, task_type: str) -> WorkflowVersion:
    code = f"WFW{uuid.uuid4().hex[:6].upper()}"
    definition = WorkflowDefinition(workflow_code=code, workflow_name="Worker test workflow")
    db.add(definition)
    db.flush()
    version = WorkflowVersion(
        workflow_definition_id=definition.id,
        version_number=1,
        definition={"workflow_code": code, "steps": [
            {"code": "A", "title": "Only step", "task_type": task_type},
        ]},
        approved_at=utcnow(),
    )
    db.add(version)
    db.flush()
    return version


def _run_events(db, run_id) -> list[OutboxEvent]:
    return list(
        db.execute(
            select(OutboxEvent)
            .where(OutboxEvent.aggregate_type == "workflow_run", OutboxEvent.aggregate_id == run_id)
            .order_by(OutboxEvent.created_at)
        ).scalars()
    )


def test_pending_events_are_published_and_recorded(db, queue):
    row = OutboxEvent(
        event_type="task.created",
        aggregate_type="task",
        aggregate_id=uuid.uuid4(),
        event_payload={"task": "example"},
        available_at=utcnow(),
    )
    db.add(row)
    db.flush()

    # Other tests leave pending rows behind, and the publisher takes them in
    # creation order, so ask for enough that this row is certainly in the batch.
    published = publisher.publish_pending(db, limit=500)
    db.flush()

    assert published >= 1
    assert row.status == OutboxStatus.PUBLISHED
    assert row.published_at is not None
    delivered = next(payload for _topic, payload in queue.published if payload["event_id"] == str(row.id))
    # The payload reaches the queue: the publisher used to read a column that does not exist.
    assert delivered["payload"] == {"task": "example"}


def test_a_second_delivery_is_a_duplicate_and_does_nothing(db, queue):
    row = OutboxEvent(
        event_type="task.created",
        aggregate_type="task",
        aggregate_id=uuid.uuid4(),
        available_at=utcnow(),
    )
    db.add(row)
    db.flush()
    publisher.publish_pending(db)
    db.flush()
    message = dict(queue.published[-1][1])

    assert consumer.handle_event(db, message) == "ignored", "a task event has no run to advance"
    assert consumer.handle_event(db, message) == "duplicate"

    claimed = list(db.execute(select(ConsumedEvent).where(ConsumedEvent.event_id == row.id)).scalars())
    assert len(claimed) == 1
    assert claimed[0].outcome == "ignored"


def test_a_workflow_event_advances_its_run_once(db, queue):
    """The engine moves the run, and a duplicate delivery does not move it again."""
    task_type = f"wt{uuid.uuid4().hex[:8]}"
    engine.register_executor(task_type, lambda context: {"step": context.step.step_code})
    version = _version(db, task_type)
    run = engine.start_run(db, version=version, client_id=None)
    db.flush()

    started = [row for row in _run_events(db, run.id) if row.event_type == "workflow.run.started"]
    assert started, "starting a run left no workflow.run.started event"

    publisher.publish_pending(db)
    db.flush()
    message = next(
        payload for _topic, payload in queue.published if payload["event_id"] == str(started[0].id)
    )

    assert consumer.handle_event(db, message) == "processed"
    apply_scope(db, None, True)  # handle_event commits, which clears the scope
    db.refresh(run)
    assert run.status is RunStatus.COMPLETED, "the consumer did not advance the run"

    assert consumer.handle_event(db, message) == "duplicate"
    apply_scope(db, None, True)
    db.refresh(run)
    assert run.status is RunStatus.COMPLETED
    assert len(_run_events(db, run.id)) >= 2, "the step did not complete a second time"


def test_an_event_for_another_aggregate_is_recorded_as_ignored(db, queue):
    row = OutboxEvent(
        event_type="invoice.approved",
        aggregate_type="invoice",
        aggregate_id=uuid.uuid4(),
        available_at=utcnow(),
    )
    db.add(row)
    db.flush()
    publisher.publish_pending(db)
    db.flush()
    message = dict(queue.published[-1][1])

    assert consumer.handle_event(db, message) == "ignored"
    claimed = db.execute(select(ConsumedEvent).where(ConsumedEvent.event_id == row.id)).scalar_one()
    assert claimed.outcome == "ignored"
    assert claimed.aggregate_type == "invoice"


def test_the_worker_publishes_and_consumes_in_one_pass(db, queue):
    """The entry point, end to end against the in-process queue."""
    task_type = f"wt{uuid.uuid4().hex[:8]}"
    engine.register_executor(task_type, lambda context: {"step": context.step.step_code})
    version = _version(db, task_type)
    run = engine.start_run(db, version=version, client_id=None)
    _commit(db)

    result = run_once(worker_id="worker-test")
    assert result["published"] >= 1
    assert result["processed"] >= 1, result

    apply_scope(db, None, True)  # run_once commits in its own session
    db.refresh(run)
    assert run.status is RunStatus.COMPLETED
    claimed = db.execute(
        select(ConsumedEvent).where(
            ConsumedEvent.aggregate_id == run.id, ConsumedEvent.aggregate_type == "workflow_run"
        )
    ).scalars().all()
    assert claimed and claimed[0].handler == consumer.HANDLER

    # A second pass publishes only what the first pass's work produced: an event
    # that was already delivered is never delivered again.
    first_pass = {payload["event_id"] for _topic, payload in queue.published}
    again = run_once(worker_id="worker-test")
    second_pass = {
        payload["event_id"] for _topic, payload in queue.published[len(first_pass):]
    }
    assert again["published"] == len(second_pass)
    assert not (first_pass & second_pass)
    assert again["duplicates"] == 0


def test_an_event_without_an_id_is_ignored(db, queue):
    assert consumer.handle_event(db, {"event_type": "task.created"}) == "ignored"


def test_every_event_in_one_pass_is_processed(db, queue):
    """The pass must not lose its scope after its first commit.

    Each event used to be handled in one session; the first commit cleared the
    transaction-local scope, so every later event in the same pass saw an empty
    database and was quietly recorded as ignored.
    """
    runs = []
    for _ in range(2):
        task_type = f"wt{uuid.uuid4().hex[:8]}"
        engine.register_executor(task_type, lambda context: {"step": context.step.step_code})
        version = _version(db, task_type)
        runs.append(engine.start_run(db, version=version, client_id=None))
    _commit(db)

    result = run_once(worker_id="worker-test")
    assert result["processed"] >= 2, result
    assert result["failed"] == 0

    for run in runs:
        apply_scope(db, None, True)
        db.refresh(run)
        assert run.status is RunStatus.COMPLETED


def test_the_transient_error_this_module_raises_is_the_engine_typed_error():
    """The import is the thing under test, not a formality.

    ``raise TransientError(...)`` in a module that never imported it raises
    ``NameError``, and the engine's ``except Exception`` branch converts that into
    the very transient failure the retry test was written to exercise: the test
    stayed green while proving nothing about the typed error. Deleting the import
    fails here first.
    """
    assert TransientError.__module__ == "app.workflow_engine.retry"
    assert issubclass(TransientError, StepError)
    error = TransientError("upstream timed out")
    assert error.category is FailureCategory.TEMPORARY_NETWORK
    assert error.message == "upstream timed out"


def test_a_scheduled_retry_is_picked_up_when_it_falls_due(db, queue):
    """A transient failure schedules a retry; the sweep is what comes back for it.

    The failure has to be the typed ``TransientError`` this module imports, not a
    ``NameError`` dressed as one: the recorded category and reason below are the
    engine's, taken from the exception the callback actually raised.
    """
    from app.modules.workflows.models import StepStatus, WorkflowStep

    task_type = f"wt{uuid.uuid4().hex[:8]}"
    attempts = {"n": 0}
    raised: list[TransientError] = []

    def flaky(context):
        attempts["n"] += 1
        if attempts["n"] == 1:
            error = TransientError("upstream timed out")
            raised.append(error)
            raise error
        return {"step": context.step.step_code}

    engine.register_executor(task_type, flaky)
    version = _version(db, task_type)
    run = engine.start_run(db, version=version, client_id=None)
    engine.advance(db, run.id)
    _commit(db)

    step = db.execute(
        select(WorkflowStep).where(WorkflowStep.workflow_run_id == run.id)
    ).scalar_one()
    assert step.status is StepStatus.RETRY_SCHEDULED
    assert step.next_attempt_at is not None

    # The engine saw the callback's own typed error, not a wrapper around a
    # NameError: the category comes from StepError and the reason is the message
    # the callback passed, not "name 'TransientError' is not defined".
    assert step.failure_category == FailureCategory.TEMPORARY_NETWORK.value
    assert step.failure_reason == "upstream timed out"
    assert step.attempt_count == 1
    assert len(raised) == 1, "the first attempt must have raised exactly one error"
    assert type(raised[0]) is TransientError
    assert raised[0].category is FailureCategory.TEMPORARY_NETWORK

    # Before the retry falls due the sweep leaves it alone.
    assert run.id not in engine.due_retries(db)
    assert run_once(worker_id="worker-test")["retried"] == 0
    db.refresh(step)
    assert step.status is StepStatus.RETRY_SCHEDULED

    # Once due, the sweep runs it and the run finishes.
    step.next_attempt_at = utcnow()
    db.commit()
    apply_scope(db, None, True)
    result = run_once(worker_id="worker-test")
    assert result["retried"] >= 1, result
    db.refresh(run)
    assert run.status is RunStatus.COMPLETED
    assert attempts["n"] == 2, "the retry must be the second call, not a fresh run"


def test_the_worker_runs_as_its_own_process():
    """Importing the worker must be enough to know every table it writes.

    Run as a process it imports nothing else. A partial model registry made the
    engine fail on a foreign key it could not resolve, so the tables the engine
    writes have to be in metadata before anything runs. A fresh interpreter with
    no conftest is what the command line gets.
    """
    import pathlib
    import subprocess
    import sys

    backend = pathlib.Path(__file__).resolve().parents[1]
    script = (
        "import app.workflow_engine.worker\n"
        "from app.core.database import Base\n"
        "needed = ['core.clients', 'ops.tasks', 'core.agent_roles', 'ops.workflow_runs',\n"
        "          'ops.workflow_steps', 'ops.outbox_events', 'ops.consumed_events']\n"
        "print('missing:', [name for name in needed if name not in Base.metadata.tables])\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=backend,
        capture_output=True,
        text=True,
        env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(backend)},
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert "missing: []" in result.stdout, result.stdout


def test_the_publisher_takes_pending_rows_in_creation_order_up_to_its_limit(db, queue):
    """Why a test that publishes must ask for a big enough batch.

    Other modules leave pending rows behind, and the publisher takes them oldest
    first up to `limit`. A test that expects its own fresh row to be delivered has
    to allow for the backlog, or it silently publishes somebody else's events.
    """
    rows = []
    for _ in range(55):
        row = OutboxEvent(
            event_type="task.updated",
            aggregate_type="task",
            aggregate_id=uuid.uuid4(),
            available_at=utcnow(),
        )
        db.add(row)
        rows.append(row)
    db.flush()

    assert publisher.publish_pending(db, limit=50) == 50
    db.flush()
    assert rows[0].status == OutboxStatus.PUBLISHED
    assert rows[-1].status == OutboxStatus.PENDING, "the newest row is outside a 50-row batch"

    assert publisher.publish_pending(db, limit=500) >= 1
    db.flush()
    assert rows[-1].status == OutboxStatus.PUBLISHED


def test_a_missing_executor_fails_the_run_once_and_the_worker_leaves_it_alone(db, queue):
    """R1 at the worker: the terminal failure is recorded once, never retried.

    A task type with no registered executor cannot be fixed by waiting, so the
    pass that meets it must fail the run and the sweep must not come back for it.
    """
    task_type = f"missing{uuid.uuid4().hex[:8]}"
    version = _version(db, task_type)
    run = engine.start_run(db, version=version, client_id=None)
    _commit(db)

    first = run_once(worker_id="worker-test")
    assert first["processed"] >= 1, first
    assert first["failed"] == 0, first

    apply_scope(db, None, True)
    db.refresh(run)
    assert run.status is RunStatus.FAILED

    step = db.execute(
        select(WorkflowStep).where(WorkflowStep.workflow_run_id == run.id)
    ).scalar_one()
    assert step.status is StepStatus.FAILED
    assert step.attempt_count == 1

    second = run_once(worker_id="worker-test")
    assert second["retried"] == 0, second
    assert second["failed"] == 0, second

    apply_scope(db, None, True)
    db.refresh(step)
    db.refresh(run)
    assert step.status is StepStatus.FAILED
    assert step.attempt_count == 1, "the worker retried a terminal failure"
    assert run.status is RunStatus.FAILED
