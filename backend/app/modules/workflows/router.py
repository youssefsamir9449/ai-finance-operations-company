"""Workflow APIs (TIS-001 Part 6.8).

Only an approved workflow version may run, and the engine advances runs; these
endpoints create definitions, versions, runs and lifecycle changes.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import effective_tenant_filter, ensure_tenant_access, require
from app.core.exceptions import Conflict, NotFound, RuleViolation
from app.modules.audit import service as audit
from app.modules.identity.provider import Principal
from app.modules.workflows.models import (
    RunStatus,
    WorkflowDefinition,
    WorkflowRun,
    WorkflowStatus,
    WorkflowStep,
    WorkflowVersion,
)
from app.modules.workflows.schemas import (
    WorkflowCreate,
    WorkflowOut,
    WorkflowRunCreate,
    WorkflowRunOut,
    WorkflowStepOut,
    WorkflowVersionCreate,
    WorkflowVersionOut,
)
from app.workflow_engine import engine, outbox

router = APIRouter(tags=["workflow"])


def _definition(db: Session, definition_id: uuid.UUID) -> WorkflowDefinition:
    definition = db.get(WorkflowDefinition, definition_id)
    if definition is None:
        raise NotFound("workflow not found")
    return definition


def _run_out(db: Session, run: WorkflowRun) -> WorkflowRunOut:
    steps = list(
        db.execute(
            select(WorkflowStep)
            .where(WorkflowStep.workflow_run_id == run.id)
            .order_by(WorkflowStep.sequence_number)
        ).scalars()
    )
    payload = WorkflowRunOut.model_validate(run)
    payload.steps = [WorkflowStepOut.model_validate(step) for step in steps]
    return payload


def _run(db: Session, run_id: uuid.UUID, principal: Principal) -> WorkflowRun:
    run = db.get(WorkflowRun, run_id)
    if run is None:
        raise NotFound("workflow run not found")
    ensure_tenant_access(principal, run.tenant_id)
    return run


@router.get("/workflows", response_model=list[WorkflowOut])
def list_workflows(
    db: Session = Depends(get_db), principal: Principal = Depends(require("workflow:read"))
) -> list[WorkflowDefinition]:
    return list(
        db.execute(select(WorkflowDefinition).order_by(WorkflowDefinition.workflow_code)).scalars()
    )


@router.post("/workflows", response_model=WorkflowOut, status_code=201)
def create_workflow(
    payload: WorkflowCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("workflow:controlled_write")),
) -> WorkflowDefinition:
    existing = db.execute(
        select(WorkflowDefinition).where(WorkflowDefinition.workflow_code == payload.workflow_code)
    ).scalar_one_or_none()
    if existing is not None:
        raise Conflict("workflow code already exists")
    definition = WorkflowDefinition(**payload.model_dump(), status=WorkflowStatus.DRAFT)
    db.add(definition)
    db.flush()
    audit.record(
        db,
        event_type="workflow.created",
        entity_type="workflow_definition",
        entity_id=definition.id,
        actor_user_id=principal.user_id,
        summary=f"workflow {definition.workflow_code} created",
    )
    return definition


@router.get("/workflows/{definition_id}", response_model=WorkflowOut)
def get_workflow(
    definition_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("workflow:read")),
) -> WorkflowDefinition:
    return _definition(db, definition_id)


@router.post("/workflows/{definition_id}/versions", response_model=WorkflowVersionOut, status_code=201)
def create_version(
    definition_id: uuid.UUID,
    payload: WorkflowVersionCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("workflow:controlled_write")),
) -> WorkflowVersion:
    definition = _definition(db, definition_id)
    steps = (payload.definition or {}).get("steps")
    if not isinstance(steps, list) or not steps:
        raise RuleViolation("a workflow definition needs at least one step")
    codes = [step.get("code") for step in steps]
    if any(not code for code in codes) or len(set(codes)) != len(codes):
        raise RuleViolation("every step needs a unique code")
    for step in steps:
        for dependency in step.get("depends_on") or []:
            if dependency not in codes:
                raise RuleViolation(f"step {step['code']} depends on unknown step {dependency}")
            if dependency == step["code"]:
                raise RuleViolation("a step cannot depend on itself")

    last = db.execute(
        select(WorkflowVersion)
        .where(WorkflowVersion.workflow_definition_id == definition.id)
        .order_by(WorkflowVersion.version_number.desc())
    ).scalars().first()
    version = WorkflowVersion(
        workflow_definition_id=definition.id,
        version_number=(last.version_number + 1) if last else 1,
        definition=payload.definition,
        input_schema=payload.input_schema,
        output_schema=payload.output_schema,
    )
    db.add(version)
    db.flush()
    return version


@router.post("/workflows/{definition_id}/activate", response_model=WorkflowVersionOut)
def activate_workflow(
    definition_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("workflow:controlled_write")),
) -> WorkflowVersion:
    """Approve the newest version so it may run (TIS-001 Part 6.8)."""
    definition = _definition(db, definition_id)
    version = db.execute(
        select(WorkflowVersion)
        .where(WorkflowVersion.workflow_definition_id == definition.id)
        .order_by(WorkflowVersion.version_number.desc())
    ).scalars().first()
    if version is None:
        raise NotFound("workflow has no versions")
    if version.approved_at is None:
        version.approved_at = datetime.now(timezone.utc)
        version.approval_status = "approved"
        version.approved_by_user_id = principal.user_id
    definition.status = WorkflowStatus.ACTIVE
    db.flush()
    audit.record(
        db,
        event_type="workflow.activated",
        entity_type="workflow_version",
        entity_id=version.id,
        actor_user_id=principal.user_id,
        summary=f"workflow {definition.workflow_code} v{version.version_number} activated",
    )
    return version


@router.post("/workflow-runs", response_model=WorkflowRunOut, status_code=201)
def start_workflow_run(
    payload: WorkflowRunCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("workflow:controlled_write")),
) -> WorkflowRunOut:
    if payload.client_id is not None:
        ensure_tenant_access(principal, payload.client_id)
    if payload.workflow_definition_id is not None:
        definition = _definition(db, payload.workflow_definition_id)
    elif payload.workflow_code:
        definition = db.execute(
            select(WorkflowDefinition).where(
                WorkflowDefinition.workflow_code == payload.workflow_code
            )
        ).scalar_one_or_none()
        if definition is None:
            raise NotFound("workflow not found")
    else:
        raise RuleViolation("send workflow_code or workflow_definition_id")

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
        input_data=payload.input_data,
        actor_id=str(principal.user_id),
    )
    audit.record(
        db,
        event_type="workflow_run.started",
        entity_type="workflow_run",
        entity_id=run.id,
        tenant_id=run.tenant_id,
        actor_user_id=principal.user_id,
        summary=f"workflow run for {definition.workflow_code} started",
    )
    return _run_out(db, run)


@router.get("/workflow-runs", response_model=list[WorkflowRunOut])
def list_workflow_runs(
    workflow_definition_id: uuid.UUID | None = None,
    status: RunStatus | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("workflow:read")),
) -> list[WorkflowRunOut]:
    """Runs, newest first (TIS-001 Part 8.3 F-06 workflow monitor).

    The monitor cannot show a run it cannot list, and until now only a single run
    could be fetched by id. Scoped by tenant the same way every other read is.
    """
    statement = select(WorkflowRun).order_by(WorkflowRun.created_at.desc()).limit(limit)
    tenant = effective_tenant_filter(principal)
    if tenant is not None:
        statement = statement.where(WorkflowRun.tenant_id == tenant)
    if workflow_definition_id is not None:
        versions = select(WorkflowVersion.id).where(
            WorkflowVersion.workflow_definition_id == workflow_definition_id
        )
        statement = statement.where(WorkflowRun.workflow_version_id.in_(versions))
    if status is not None:
        statement = statement.where(WorkflowRun.status == status)
    runs = list(db.execute(statement).scalars())
    return [_run_out(db, run) for run in runs]


@router.get("/workflow-runs/{run_id}", response_model=WorkflowRunOut)
def get_workflow_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("workflow:read")),
) -> WorkflowRunOut:
    return _run_out(db, _run(db, run_id, principal))


@router.post("/workflow-runs/{run_id}/pause", response_model=WorkflowRunOut)
def pause_workflow_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("workflow:controlled_write")),
) -> WorkflowRunOut:
    run = _run(db, run_id, principal)
    if run.status.terminal:
        raise Conflict(f"run is already {run.status.value}")
    engine.pause_run(db, run)
    return _run_out(db, run)


@router.post("/workflow-runs/{run_id}/resume", response_model=WorkflowRunOut)
def resume_workflow_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("workflow:controlled_write")),
) -> WorkflowRunOut:
    run = _run(db, run_id, principal)
    if run.status not in {RunStatus.PAUSED, RunStatus.INTERRUPTED}:
        raise Conflict(f"run is {run.status.value}; only a paused or interrupted run can resume")
    engine.resume_run(db, run)
    outbox.emit(
        db,
        event_type="workflow.run.resumed",
        aggregate_type="workflow_run",
        aggregate_id=run.id,
        payload={"run_id": str(run.id)},
    )
    return _run_out(db, run)


@router.post("/workflow-runs/{run_id}/cancel", response_model=WorkflowRunOut)
def cancel_workflow_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("workflow:controlled_write")),
) -> WorkflowRunOut:
    run = _run(db, run_id, principal)
    if run.status.terminal:
        raise Conflict(f"run is already {run.status.value}")
    engine.cancel_run(db, run)
    return _run_out(db, run)
