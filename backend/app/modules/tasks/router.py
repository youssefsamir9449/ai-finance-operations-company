"""Task APIs (TIS-001 Part 6.7, Part 7.1)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import effective_tenant_filter, ensure_tenant_access, require
from app.core.exceptions import Conflict, NotFound, RuleViolation, ValidationFailure
from app.core.identifiers import next_task_code
from app.modules.agents.models import AgentInstance
from app.modules.audit import service as audit
from app.modules.identity.provider import Principal
from app.modules.tasks.models import Task, TaskEvent, TaskStatus
from app.modules.tasks.schemas import TaskAssign, TaskCreate, TaskEventOut, TaskOut, TaskUpdate
from app.modules.workflows.models import WorkflowDefinition, WorkflowStatus, WorkflowVersion
from app.security_engine import kill_switch

router = APIRouter(tags=["task"])


def _get_task(db: Session, task_id: uuid.UUID, principal: Principal) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise NotFound("task not found")
    ensure_tenant_access(principal, task.tenant_id)
    return task


def _next_task_code(db: Session) -> str:
    """A code the database allocates, so two creates cannot receive the same one."""
    return next_task_code(db)


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    client_id: uuid.UUID | None = None,
    status: TaskStatus | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:read")),
) -> list[Task]:
    statement = select(Task).order_by(Task.created_at.desc())
    tenant = effective_tenant_filter(principal)
    if tenant is not None:
        statement = statement.where(Task.tenant_id == tenant)
    elif client_id is not None:
        statement = statement.where(Task.client_id == client_id)
    if status is not None:
        statement = statement.where(Task.status == status)
    return list(db.execute(statement.limit(limit)).scalars())


@router.post("/tasks", response_model=TaskOut, status_code=201)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:prepare")),
) -> Task:
    """Create a task (TIS-001 Part 7.1).

    Backend responsibilities that exist at Milestone 4: resolve the tenant,
    verify the engagement and its service scope, reject a duplicate, generate the
    task code, record the audit event, and queue the approved workflow. Referenced
    documents are verified from Milestone 5, when documents exist.
    """
    if payload.client_id is not None:
        ensure_tenant_access(principal, payload.client_id)
        # TIS-001 Part 14.6: CLIENT_OPERATIONS_PAUSED suspends customer workflows.
        kill_switch.assert_clear(db, kill_switch.Control.CLIENT_OPERATIONS_PAUSED)
    if payload.idempotency_key:
        existing = db.execute(
            select(Task).where(Task.idempotency_key == payload.idempotency_key)
        ).scalar_one_or_none()
        if existing is not None:
            return existing

    if payload.engagement_id is not None:
        from app.modules.engagements.models import Engagement, ServiceScope

        engagement = db.get(Engagement, payload.engagement_id)
        if engagement is None:
            raise NotFound("engagement not found")
        if payload.client_id is not None and engagement.client_id != payload.client_id:
            raise Conflict("engagement does not belong to the client")
        scope = db.execute(
            select(ServiceScope).where(ServiceScope.engagement_id == engagement.id)
        ).scalars().first()
        if scope is None:
            raise RuleViolation(
                "the engagement has no service scope; the task is outside the contracted services"
            )

    task = Task(
        tenant_id=payload.client_id,
        client_id=payload.client_id,
        engagement_id=payload.engagement_id,
        task_code=_next_task_code(db),
        scope_type="client" if payload.client_id is not None else "organization",
        task_type=payload.task_type,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        due_at=payload.due_at,
        supervising_agent_role_id=payload.supervising_agent_role_id,
        idempotency_key=payload.idempotency_key,
        status=TaskStatus.READY,
    )
    db.add(task)
    db.flush()
    db.add(
        TaskEvent(
            tenant_id=task.tenant_id,
            task_id=task.id,
            event_type="created",
            new_status=TaskStatus.READY.value,
            actor_type="user",
            actor_id=str(principal.user_id),
            event_data={"input_references": [str(item) for item in payload.input_references]},
        )
    )

    if payload.workflow_code:
        from app.workflow_engine import engine

        definition = db.execute(
            select(WorkflowDefinition).where(
                WorkflowDefinition.workflow_code == payload.workflow_code
            )
        ).scalar_one_or_none()
        if definition is None:
            raise NotFound("workflow not found")
        version = db.execute(
            select(WorkflowVersion)
            .where(
                WorkflowVersion.workflow_definition_id == definition.id,
                WorkflowVersion.approved_at.isnot(None),
            )
            .order_by(WorkflowVersion.version_number.desc())
        ).scalars().first()
        if version is None:
            raise RuleViolation("only an approved workflow version may run")
        run = engine.start_run(
            db,
            version=version,
            client_id=payload.client_id,
            engagement_id=payload.engagement_id,
            input_data={"task_type": payload.task_type, "title": payload.title},
            actor_id=str(principal.user_id),
        )
        task.workflow_run_id = run.id
        db.flush()

    audit.record(
        db,
        event_type="task.created",
        entity_type="task",
        entity_id=task.id,
        tenant_id=task.tenant_id,
        actor_user_id=principal.user_id,
        summary=f"task {task.task_code} created ({task.task_type})",
    )
    return task


@router.get("/tasks/{task_id}", response_model=TaskOut)
def get_task(
    task_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:read")),
) -> Task:
    return _get_task(db, task_id, principal)


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: uuid.UUID,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:controlled_write")),
) -> Task:
    task = _get_task(db, task_id, principal)
    if task.status.terminal:
        raise Conflict(f"task is already {task.status.value}")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    task.record_version += 1
    db.flush()
    audit.record(
        db,
        event_type="task.updated",
        entity_type="task",
        entity_id=task.id,
        tenant_id=task.tenant_id,
        actor_user_id=principal.user_id,
        summary=f"task {task.task_code} updated",
    )
    return task


@router.post("/tasks/{task_id}/assign", response_model=TaskOut)
def assign_task(
    task_id: uuid.UUID,
    payload: TaskAssign,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:controlled_write")),
) -> Task:
    task = _get_task(db, task_id, principal)
    if task.status.terminal:
        raise Conflict(f"task is already {task.status.value}")
    if payload.agent_instance_id is None and payload.agent_role_id is None:
        raise Conflict("assign needs an agent instance or an agent role")
    if payload.agent_instance_id is not None:
        # An instance is bound to one tenant. Taking the id from the request
        # without checking it let a task in one client's tenant be assigned to
        # another client's agent, which is the boundary this whole record is for.
        instance = db.get(AgentInstance, payload.agent_instance_id)
        if instance is None:
            raise NotFound("agent instance not found")
        if instance.client_id != task.client_id:
            raise ValidationFailure(
                "agent instance belongs to a different client",
                details={"agent_instance_id": str(instance.id), "client_id": str(task.client_id)},
            )
        if payload.agent_role_id is not None and instance.agent_role_id != payload.agent_role_id:
            raise ValidationFailure(
                "agent instance does not host that agent role",
                details={
                    "agent_instance_id": str(instance.id),
                    "agent_role_id": str(payload.agent_role_id),
                },
            )
    task.assigned_agent_instance_id = payload.agent_instance_id
    if payload.agent_role_id is not None:
        task.supervising_agent_role_id = payload.agent_role_id
    task.status = TaskStatus.ASSIGNED
    task.record_version += 1
    db.add(
        TaskEvent(
            tenant_id=task.tenant_id,
            task_id=task.id,
            event_type="assigned",
            previous_status=TaskStatus.READY.value,
            new_status=TaskStatus.ASSIGNED.value,
            actor_type="user",
            actor_id=str(principal.user_id),
        )
    )
    db.flush()
    return task


@router.post("/tasks/{task_id}/cancel", response_model=TaskOut)
def cancel_task(
    task_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:controlled_write")),
) -> Task:
    task = _get_task(db, task_id, principal)
    if task.status.terminal:
        raise Conflict(f"task is already {task.status.value}")
    previous = task.status
    task.status = TaskStatus.CANCELLED
    task.record_version += 1
    db.add(
        TaskEvent(
            tenant_id=task.tenant_id,
            task_id=task.id,
            event_type="cancelled",
            previous_status=previous.value,
            new_status=TaskStatus.CANCELLED.value,
            actor_type="user",
            actor_id=str(principal.user_id),
        )
    )
    db.flush()
    return task


@router.post("/tasks/{task_id}/retry", response_model=TaskOut)
def retry_task(
    task_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:controlled_write")),
) -> Task:
    """Request a permitted retry (TIS-001 Part 6.7).

    A retry never overrides an approval requirement: a task that failed on an
    authorization or approval failure cannot be retried here.
    """
    task = _get_task(db, task_id, principal)
    if task.status not in {TaskStatus.FAILED, TaskStatus.INTERRUPTED}:
        raise Conflict(f"task is {task.status.value}; only a failed or interrupted task can be retried")
    if task.failure_category in {"authorization_failure", "unknown_financial_result"}:
        raise RuleViolation(
            "this failure cannot be retried automatically; it needs a decision",
            details={"category": task.failure_category},
        )
    previous = task.status
    task.status = TaskStatus.READY
    task.failure_reason = None
    task.next_attempt_at = None
    task.record_version += 1
    db.add(
        TaskEvent(
            tenant_id=task.tenant_id,
            task_id=task.id,
            event_type="retry_requested",
            previous_status=previous.value,
            new_status=TaskStatus.READY.value,
            actor_type="user",
            actor_id=str(principal.user_id),
        )
    )
    db.flush()
    return task


@router.get("/tasks/{task_id}/events", response_model=list[TaskEventOut])
def list_task_events(
    task_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:read")),
) -> list[TaskEvent]:
    _get_task(db, task_id, principal)
    return list(
        db.execute(
            select(TaskEvent).where(TaskEvent.task_id == task_id).order_by(TaskEvent.created_at)
        ).scalars()
    )


@router.get("/tasks/{task_id}/evidence")
def task_evidence(
    task_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:read")),
) -> dict:
    """Evidence recorded for the task: its step results and event trail."""
    from app.modules.workflows.models import WorkflowStep

    task = _get_task(db, task_id, principal)
    steps = list(
        db.execute(
            select(WorkflowStep).where(WorkflowStep.task_id == task.id)
        ).scalars()
    )
    return {
        "task_id": str(task.id),
        "task_code": task.task_code,
        "status": task.status.value,
        "attempts": task.attempt_count,
        "results": [step.result for step in steps if step.result],
        "steps": [
            {
                "step_code": step.step_code,
                "status": step.status.value,
                "attempts": step.attempt_count,
                "completed_at": step.completed_at.isoformat() if step.completed_at else None,
            }
            for step in steps
        ],
    }
