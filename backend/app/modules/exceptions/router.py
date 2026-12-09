"""Exception API (TIS-001 Part 6.11).

Exceptions are operational problems an Agent or a human raises against a task
or a client. The list, the detail and the four operations are the whole surface
the Technical Implementation Specification names; the vocabulary of ``status``,
``severity`` and ``category`` is not stated by any document, so callers supply
it and this module stores it unchanged.

``ops.exceptions`` carries no ``created_at`` column (DBI-001 Part 13), so the
newest-first order uses the primary key: identifiers are UUIDv7, which sorts by
creation time.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require
from app.core.exceptions import Forbidden, NotFound
from app.modules.audit import service as audit
from app.modules.exceptions.models import ExceptionRecord
from app.modules.exceptions.schemas import (
    ExceptionAssign,
    ExceptionCreate,
    ExceptionEscalate,
    ExceptionOut,
    ExceptionResolve,
)
from app.modules.identity.models import ClientUser
from app.modules.identity.provider import Principal

router = APIRouter(prefix="/exceptions", tags=["exceptions"])


def _visible_client_ids(db: Session, principal: Principal) -> list[uuid.UUID] | None:
    """``None`` means every client; otherwise the caller's own clients."""
    if principal.corporate_scope:
        return None
    return list(
        db.execute(
            select(ClientUser.client_id).where(ClientUser.user_id == principal.user_id)
        ).scalars()
    )


def _get(db: Session, principal: Principal, exception_id: uuid.UUID) -> ExceptionRecord:
    record = db.get(ExceptionRecord, exception_id)
    if record is None:
        raise NotFound("exception not found")
    visible = _visible_client_ids(db, principal)
    if visible is not None and record.client_id not in visible:
        # Same answer as a missing row: a caller must not learn that another
        # client's exception exists.
        raise NotFound("exception not found")
    return record


@router.get("", response_model=list[ExceptionOut])
def list_exceptions(
    status: str | None = Query(default=None, max_length=30),
    severity: str | None = Query(default=None, max_length=10),
    client_id: uuid.UUID | None = Query(default=None),
    task_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:read")),
) -> list[ExceptionRecord]:
    statement = select(ExceptionRecord)
    if status is not None:
        statement = statement.where(ExceptionRecord.status == status)
    if severity is not None:
        statement = statement.where(ExceptionRecord.severity == severity)
    if client_id is not None:
        statement = statement.where(ExceptionRecord.client_id == client_id)
    if task_id is not None:
        statement = statement.where(ExceptionRecord.task_id == task_id)
    visible = _visible_client_ids(db, principal)
    if visible is not None:
        statement = statement.where(ExceptionRecord.client_id.in_(visible))
    return list(db.execute(statement.order_by(ExceptionRecord.id.desc()).limit(limit)).scalars())


@router.post("", response_model=ExceptionOut, status_code=201)
def create_exception(
    payload: ExceptionCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:controlled_write")),
) -> ExceptionRecord:
    visible = _visible_client_ids(db, principal)
    if visible is not None and payload.client_id not in visible:
        raise Forbidden("an exception can only be raised on a client the caller can see")
    record = ExceptionRecord(**payload.model_dump())
    db.add(record)
    db.flush()
    audit.record(
        db,
        event_type="exception.created",
        entity_type="exception",
        entity_id=record.id,
        actor_user_id=principal.user_id,
        summary=f"exception raised: {record.exception_code or record.id}",
        payload={"severity": record.severity, "status": record.status},
    )
    db.flush()
    return record


@router.get("/{exception_id}", response_model=ExceptionOut)
def get_exception(
    exception_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:read")),
) -> ExceptionRecord:
    return _get(db, principal, exception_id)


@router.post("/{exception_id}/assign", response_model=ExceptionOut)
def assign_exception(
    exception_id: uuid.UUID,
    payload: ExceptionAssign,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:controlled_write")),
) -> ExceptionRecord:
    record = _get(db, principal, exception_id)
    record.assigned_agent_role_id = payload.assigned_agent_role_id
    audit.record(
        db,
        event_type="exception.assigned",
        entity_type="exception",
        entity_id=record.id,
        actor_user_id=principal.user_id,
        summary=f"exception assigned to agent role {payload.assigned_agent_role_id}",
    )
    db.flush()
    return record


@router.post("/{exception_id}/resolve", response_model=ExceptionOut)
def resolve_exception(
    exception_id: uuid.UUID,
    payload: ExceptionResolve,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:controlled_write")),
) -> ExceptionRecord:
    record = _get(db, principal, exception_id)
    record.resolution = payload.resolution
    if payload.status is not None:
        record.status = payload.status
    record.resolved_at = datetime.now(timezone.utc)
    audit.record(
        db,
        event_type="exception.resolved",
        entity_type="exception",
        entity_id=record.id,
        actor_user_id=principal.user_id,
        summary=f"exception resolved: {record.exception_code or record.id}",
    )
    db.flush()
    return record


@router.post("/{exception_id}/escalate", response_model=ExceptionOut)
def escalate_exception(
    exception_id: uuid.UUID,
    payload: ExceptionEscalate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("task:controlled_write")),
) -> ExceptionRecord:
    record = _get(db, principal, exception_id)
    if payload.severity is not None:
        record.severity = payload.severity
    if payload.status is not None:
        record.status = payload.status
    audit.record(
        db,
        event_type="exception.escalated",
        entity_type="exception",
        entity_id=record.id,
        actor_user_id=principal.user_id,
        summary=f"exception escalated: {record.exception_code or record.id}",
        payload={"severity": record.severity, "reason": payload.reason},
    )
    db.flush()
    return record
