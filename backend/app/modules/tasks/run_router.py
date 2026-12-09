"""Running an agent on a task, and reading the run's trace (TIS-001 Parts 11.3, 11.6)."""
from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent_runtime import runner
from app.agent_runtime.client import MissingApiKey, ModelCallFailed
from app.agent_runtime.models import AgentRun
from app.core.database import get_db
from app.core.deps import ensure_tenant_access, require
from app.core.exceptions import NotFound, Unavailable
from app.modules.identity.provider import Principal
from app.modules.tasks.models import Task

router = APIRouter(tags=["task"])


class RunRequest(BaseModel):
    agent_role_id: uuid.UUID
    version_id: uuid.UUID | None = None
    instructions: str | None = Field(default=None, max_length=2000)
    # Resume a conversation: the run reads this session's recent turns first.
    session_id: uuid.UUID | None = None


class RunOut(BaseModel):
    run_id: uuid.UUID
    status: str
    output: dict | None = None
    model_calls: int
    tool_calls: int
    input_tokens: int
    output_tokens: int
    cost_usd: str
    error: str | None = None


class AgentRunOut(BaseModel):
    id: uuid.UUID
    agent_version_id: uuid.UUID
    task_id: uuid.UUID
    session_id: uuid.UUID | None = None
    client_id: uuid.UUID | None
    model_name: str
    execution_status: str
    trace_reference: str | None
    started_at: datetime | None
    completed_at: datetime | None
    output_summary: dict | None

    model_config = {"from_attributes": True}


def _task(db: Session, task_id: uuid.UUID, principal: Principal) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise NotFound("task not found")
    ensure_tenant_access(principal, task.client_id)
    return task


@router.post("/tasks/{task_id}/run", response_model=RunOut)
def run_task(
    task_id: uuid.UUID,
    payload: RunRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:controlled_write")),
) -> RunOut:
    task = _task(db, task_id, principal)
    try:
        result = runner.run_task(
            db,
            task_id=task.id,
            agent_role_id=payload.agent_role_id,
            version_id=payload.version_id,
            instructions=payload.instructions,
            session_id=payload.session_id,
        )
    except (MissingApiKey, ModelCallFailed) as error:
        raise Unavailable(str(error)) from error
    return RunOut(
        run_id=result.run_id,
        status=result.status,
        output=result.output,
        model_calls=result.model_calls,
        tool_calls=result.tool_calls,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        cost_usd=str(result.cost_usd),
        error=result.error,
    )


@router.get("/tasks/{task_id}/runs", response_model=list[AgentRunOut])
def list_runs(
    task_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:read")),
) -> list[AgentRun]:
    task = _task(db, task_id, principal)
    return list(
        db.execute(
            select(AgentRun).where(AgentRun.task_id == task.id).order_by(AgentRun.started_at.desc())
        ).scalars()
    )


@router.get("/agent-runs/{run_id}", response_model=AgentRunOut)
def get_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:read")),
) -> AgentRun:
    run = db.get(AgentRun, run_id)
    if run is None:
        raise NotFound("agent run not found")
    ensure_tenant_access(principal, run.client_id)
    return run
