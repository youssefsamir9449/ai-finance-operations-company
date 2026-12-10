"""Workflow engine (TIS-001 Part 12.1, 12.4, 12.5).

The engine owns what can happen next; executors only do the work of one step.
Every transition writes a ``task_events`` row and an outbox row in the same
transaction, so nothing is lost between the database and the queue.

Concurrency: a run is claimed with a lease (``locked_by`` + ``lease_expires_at``)
using a single conditional UPDATE, which is atomic in PostgreSQL, so two workers
cannot advance the same run. Steps are only executed on the
``ready -> in_progress`` transition, which makes a duplicate delivery a no-op.
"""
from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.identifiers import next_task_code
from app.core.database import utcnow
from app.modules.tasks.models import (
    DependencyType,
    Priority,
    Task,
    TaskDependency,
    TaskEvent,
    TaskStatus,
)
from app.modules.workflows.models import (
    RunStatus,
    StepStatus,
    WorkflowRun,
    WorkflowStep,
    WorkflowVersion,
)
from app.workflow_engine import outbox
from app.workflow_engine.retry import (
    FailureCategory,
    MissingExecutor,
    RateLimited,
    StepError,
    TransientError,
    decide,
)
from app.security_engine import kill_switch

DEFAULT_LEASE_SECONDS = 120


@dataclass
class StepContext:
    db: Session
    run: WorkflowRun
    step: WorkflowStep
    task: Task
    attempt: int


Executor = Callable[[StepContext], dict]

EXECUTORS: dict[str, Executor] = {}


def register_executor(task_type: str, executor: Executor) -> None:
    EXECUTORS[task_type] = executor


def executor_for(task_type: str) -> Executor:
    """The executor registered for ``task_type``. There is no default (R1).

    This used to fall back to a placeholder that answered ``{"status": "ok"}``,
    so a run with no business logic behind it completed its steps and reported
    success. An unregistered task type now raises a typed, non-retryable failure
    that ``advance()`` records on the step, the task and the run.
    """
    try:
        return EXECUTORS[task_type]
    except KeyError:
        raise MissingExecutor(task_type) from None


def _task_event(
    db: Session,
    task: Task,
    event_type: str,
    previous: TaskStatus | None,
    new: TaskStatus | None,
    *,
    actor_type: str = "system",
    actor_id: str | None = None,
    data: dict | None = None,
) -> TaskEvent:
    event = TaskEvent(
        tenant_id=task.tenant_id,
        task_id=task.id,
        event_type=event_type,
        previous_status=previous.value if previous else None,
        new_status=new.value if new else None,
        actor_type=actor_type,
        actor_id=actor_id,
        event_data=data,
    )
    db.add(event)
    return event


def _transition(
    db: Session,
    task: Task,
    new: TaskStatus,
    event_type: str,
    *,
    actor_type: str = "system",
    actor_id: str | None = None,
    data: dict | None = None,
) -> None:
    previous = task.status
    task.status = new
    task.record_version += 1
    _task_event(db, task, event_type, previous, new, actor_type=actor_type, actor_id=actor_id, data=data)
    outbox.emit(
        db,
        event_type=f"task.{event_type}",
        aggregate_type="task",
        aggregate_id=task.id,
        payload={"task_id": str(task.id), "status": new.value},
    )


# --------------------------------------------------------------------- start
def start_run(
    db: Session,
    *,
    version: WorkflowVersion,
    client_id: uuid.UUID | None,
    engagement_id: uuid.UUID | None = None,
    input_data: dict | None = None,
    actor_type: str = "user",
    actor_id: str | None = None,
    idempotency_key: str | None = None,
) -> WorkflowRun:
    """Create a run and materialise its steps and tasks."""
    definition = version.definition or {}
    steps = definition.get("steps") or []
    if not steps:
        raise ValueError("workflow version has no steps")
    if client_id is not None:
        # TIS-001 Part 14.6: CLIENT_OPERATIONS_PAUSED suspends customer workflows.
        kill_switch.assert_clear(db, kill_switch.Control.CLIENT_OPERATIONS_PAUSED)

    run = WorkflowRun(
        tenant_id=client_id,
        workflow_version_id=version.id,
        client_id=client_id,
        engagement_id=engagement_id,
        status=RunStatus.PENDING,
        correlation_id=uuid.uuid4(),
        input_data=input_data,
    )
    db.add(run)
    db.flush()

    created: dict[str, Task] = {}
    for index, spec in enumerate(steps, start=1):
        code = spec["code"]
        step = WorkflowStep(
            tenant_id=client_id,
            workflow_run_id=run.id,
            step_code=code,
            sequence_number=index,
            status=StepStatus.PENDING,
        )
        db.add(step)
        db.flush()

        task = Task(
            tenant_id=client_id,
            client_id=client_id,
            engagement_id=engagement_id,
            workflow_run_id=run.id,
            task_code=next_task_code(db, f"{definition.get('workflow_code', 'WF')}-{code}"),
            task_type=spec.get("task_type", "generic"),
            title=spec.get("title") or code,
            description=spec.get("description"),
            scope_type="client" if client_id is not None else "organization",
            priority=Priority(spec.get("priority", "P3")),
            status=TaskStatus.PENDING,
            supervising_agent_role_id=spec.get("supervising_agent_role_id"),
            idempotency_key=f"{run.id}:{code}" if idempotency_key is None else f"{idempotency_key}:{code}",
        )
        db.add(task)
        db.flush()
        step.task_id = task.id
        created[code] = task

    for spec in steps:
        for dependency in spec.get("depends_on") or []:
            db.add(
                TaskDependency(
                    task_id=created[spec["code"]].id,
                    depends_on_task_id=created[dependency].id,
                    dependency_type=DependencyType.FINISH_TO_START,
                )
            )

    _transition(db, created[steps[0]["code"]], TaskStatus.READY, "created")
    run.status = RunStatus.RUNNING
    run.started_at = utcnow()
    db.flush()
    outbox.emit(
        db,
        event_type="workflow.run.started",
        aggregate_type="workflow_run",
        aggregate_id=run.id,
        payload={"run_id": str(run.id), "steps": [spec["code"] for spec in steps]},
    )
    return run


# --------------------------------------------------------------------- claim
def claim_run(
    db: Session,
    run_id: uuid.UUID,
    *,
    worker_id: str,
    now: datetime | None = None,
    lease_seconds: int = DEFAULT_LEASE_SECONDS,
) -> bool:
    """Take the execution lease on a run. Atomic, so only one worker wins."""
    moment = now or utcnow()
    result = db.execute(
        update(WorkflowRun)
        .where(
            WorkflowRun.id == run_id,
            WorkflowRun.status.in_([RunStatus.RUNNING, RunStatus.PENDING]),
            (WorkflowRun.locked_by.is_(None))
            | (WorkflowRun.lease_expires_at.is_(None))
            | (WorkflowRun.lease_expires_at < moment),
        )
        .values(
            locked_by=worker_id,
            lease_expires_at=moment + timedelta(seconds=lease_seconds),
            record_version=WorkflowRun.record_version + 1,
        )
    )
    db.flush()
    return result.rowcount == 1


def _release(db: Session, run: WorkflowRun) -> None:
    run.locked_by = None
    run.lease_expires_at = None
    db.flush()


# ------------------------------------------------------------------- advance
def _dependencies_met(db: Session, task: Task) -> bool:
    dependencies = db.execute(
        select(TaskDependency).where(TaskDependency.task_id == task.id)
    ).scalars()
    for dependency in dependencies:
        upstream = db.get(Task, dependency.depends_on_task_id)
        if upstream is None or upstream.status is not TaskStatus.COMPLETED:
            return False
        dependency.status = "satisfied"
    return True


def _fail_step(
    db: Session,
    run: WorkflowRun,
    step: WorkflowStep,
    task: Task,
    error: StepError,
    now: datetime,
) -> None:
    decision = decide(
        error.category,
        step.attempt_count,
        retry_after_seconds=getattr(error, "retry_after_seconds", None),
    )
    step.failure_category = error.category.value
    step.failure_reason = error.message
    task.failure_category = error.category.value
    task.failure_reason = error.message

    if decision.retry:
        step.status = StepStatus.RETRY_SCHEDULED
        step.next_attempt_at = now + timedelta(seconds=decision.delay_seconds)
        task.next_attempt_at = step.next_attempt_at
        _transition(
            db,
            task,
            TaskStatus.READY,
            "retry_scheduled",
            data={"category": error.category.value, "delay": decision.delay_seconds, "reason": decision.reason},
        )
        outbox.emit(
            db,
            event_type="workflow.step.retry_scheduled",
            aggregate_type="workflow_step",
            aggregate_id=step.id,
            payload={"run_id": str(run.id), "step": step.step_code, "delay": decision.delay_seconds},
        )
        return

    step.status = StepStatus.FAILED
    task.completed_at = now
    _transition(
        db,
        task,
        TaskStatus.FAILED,
        "failed",
        data={
            "category": error.category.value,
            "reason": decision.reason,
            "task_type": task.task_type,
        },
    )
    run.status = RunStatus.FAILED
    run.failure_reason = f"{step.step_code}: {error.message}"
    run.completed_at = now
    outbox.emit(
        db,
        event_type="workflow.run.failed",
        aggregate_type="workflow_run",
        aggregate_id=run.id,
        payload={"run_id": str(run.id), "step": step.step_code, "category": error.category.value},
    )


def advance(
    db: Session,
    run_id: uuid.UUID,
    *,
    worker_id: str = "worker-inline",
    now: datetime | None = None,
    already_claimed: bool = False,
) -> WorkflowRun:
    """Run every step that is ready, then return the run."""
    moment = now or utcnow()
    run = db.get(WorkflowRun, run_id)
    if run is None:
        raise LookupError(f"workflow run {run_id} not found")
    if run.status.terminal or run.status is RunStatus.PAUSED:
        return run
    if not already_claimed and not claim_run(db, run_id, worker_id=worker_id, now=moment):
        # Another worker owns it, or the lease is still valid.
        return run

    db.refresh(run)
    steps = list(
        db.execute(
            select(WorkflowStep)
            .where(WorkflowStep.workflow_run_id == run.id)
            .order_by(WorkflowStep.sequence_number)
        ).scalars()
    )

    progressed = True
    while progressed and not run.status.terminal:
        progressed = False
        for step in steps:
            if step.status in {StepStatus.COMPLETED, StepStatus.SKIPPED, StepStatus.CANCELLED}:
                continue
            if step.status is StepStatus.RETRY_SCHEDULED:
                if step.next_attempt_at is not None and step.next_attempt_at > moment:
                    continue
            task = db.get(Task, step.task_id) if step.task_id else None
            if task is None:
                continue
            if not _dependencies_met(db, task):
                continue
            if step.status is StepStatus.IN_PROGRESS:
                # A previous worker died mid-step: treat it as an interruption.
                step.status = StepStatus.INTERRUPTED
                run.status = RunStatus.INTERRUPTED
                db.flush()
                _release(db, run)
                return run

            step.status = StepStatus.IN_PROGRESS
            step.started_at = step.started_at or moment
            step.attempt_count += 1
            if task.status is TaskStatus.PENDING:
                _transition(db, task, TaskStatus.READY, "ready")
            _transition(db, task, TaskStatus.IN_PROGRESS, "started", actor_type="agent")
            db.flush()

            context = StepContext(db=db, run=run, step=step, task=task, attempt=step.attempt_count)
            try:
                result = executor_for(task.task_type)(context)
            except StepError as error:
                _fail_step(db, run, step, task, error, moment)
                db.flush()
                progressed = True
                continue
            except Exception as error:  # unexpected: treat as transient
                _fail_step(db, run, step, task, TransientError(str(error)), moment)
                db.flush()
                progressed = True
                continue

            step.status = StepStatus.COMPLETED
            step.result = result or {}
            step.completed_at = moment
            task.completed_at = moment
            _transition(db, task, TaskStatus.COMPLETED, "completed", actor_type="agent")
            outbox.emit(
                db,
                event_type="workflow.step.completed",
                aggregate_type="workflow_step",
                aggregate_id=step.id,
                payload={"run_id": str(run.id), "step": step.step_code},
            )
            db.flush()
            progressed = True

    if all(step.status in {StepStatus.COMPLETED, StepStatus.SKIPPED} for step in steps):
        run.status = RunStatus.COMPLETED
        run.completed_at = moment
        outbox.emit(
            db,
            event_type="workflow.run.completed",
            aggregate_type="workflow_run",
            aggregate_id=run.id,
            payload={"run_id": str(run.id)},
        )

    _release(db, run)
    db.flush()
    return run


# --------------------------------------------------------------- lifecycle
def pause_run(db: Session, run: WorkflowRun) -> WorkflowRun:
    if run.status.terminal:
        raise ValueError("run already finished")
    run.status = RunStatus.PAUSED
    _release(db, run)
    db.flush()
    return run


def resume_run(db: Session, run: WorkflowRun) -> WorkflowRun:
    if run.status is RunStatus.PAUSED:
        run.status = RunStatus.RUNNING
    elif run.status is RunStatus.INTERRUPTED:
        run.status = RunStatus.RUNNING
        for step in db.execute(
            select(WorkflowStep).where(WorkflowStep.workflow_run_id == run.id)
        ).scalars():
            if step.status is StepStatus.INTERRUPTED:
                step.status = StepStatus.READY
    db.flush()
    return run


def cancel_run(db: Session, run: WorkflowRun) -> WorkflowRun:
    if run.status.terminal:
        raise ValueError("run already finished")
    run.status = RunStatus.CANCELLED
    run.completed_at = utcnow()
    for step in db.execute(
        select(WorkflowStep).where(WorkflowStep.workflow_run_id == run.id)
    ).scalars():
        if step.status in {StepStatus.PENDING, StepStatus.READY, StepStatus.RETRY_SCHEDULED}:
            step.status = StepStatus.CANCELLED
            if step.task_id:
                task = db.get(Task, step.task_id)
                if task and not task.status.terminal:
                    _transition(db, task, TaskStatus.CANCELLED, "cancelled")
    _release(db, run)
    db.flush()
    return run


def due_retries(db: Session, *, now: datetime | None = None, limit: int = 50) -> list[uuid.UUID]:
    """Runs holding a step whose retry is due (TIS-001 Part 12.4).

    A transient failure schedules the next attempt with a backoff. Nothing else
    wakes that run up: the retry would wait for an unrelated event. The worker
    calls this on every pass and advances what comes back.
    """
    moment = now or utcnow()
    rows = db.execute(
        select(WorkflowStep.workflow_run_id)
        .where(
            WorkflowStep.status == StepStatus.RETRY_SCHEDULED,
            WorkflowStep.next_attempt_at.isnot(None),
            WorkflowStep.next_attempt_at <= moment,
        )
        .distinct()
        .limit(limit)
    ).scalars()
    return list(rows)


def interrupt_expired(db: Session, now: datetime | None = None) -> int:
    """Mark runs whose lease expired as interrupted (TIS-001 Part 12.5)."""
    moment = now or utcnow()
    runs = db.execute(
        select(WorkflowRun).where(
            WorkflowRun.status.in_([RunStatus.RUNNING, RunStatus.PENDING]),
            WorkflowRun.locked_by.isnot(None),
            WorkflowRun.lease_expires_at < moment,
        )
    ).scalars()
    count = 0
    for run in runs:
        run.status = RunStatus.INTERRUPTED
        _release(db, run)
        for step in db.execute(
            select(WorkflowStep).where(WorkflowStep.workflow_run_id == run.id)
        ).scalars():
            if step.status is StepStatus.IN_PROGRESS:
                step.status = StepStatus.INTERRUPTED
                if step.task_id:
                    task = db.get(Task, step.task_id)
                    if task and task.status is TaskStatus.IN_PROGRESS:
                        _transition(db, task, TaskStatus.INTERRUPTED, "interrupted")
        outbox.emit(
            db,
            event_type="workflow.run.interrupted",
            aggregate_type="workflow_run",
            aggregate_id=run.id,
            payload={"run_id": str(run.id)},
        )
        count += 1
    db.flush()
    return count
