"""Support tickets: the portal's sixth function (TIS-001 Part 8.4, Part 15.2).

A client raises a ticket about their own service, corporate staff work it, and a
portal caller never sees the internal note. Status moves forward only:
open -> in_progress -> resolved -> closed, and a resolved ticket may be reopened
by the client, because a fix that did not fix anything is not a closed ticket.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import ensure_tenant_access, require
from app.core.exceptions import Conflict, NotFound, ValidationFailure
from app.modules.audit import service as audit
from app.modules.identity.provider import Principal
from app.modules.support.models import STATUSES, SupportRequest
from app.modules.support.schemas import (
    SupportRequestCreate,
    SupportRequestOut,
    SupportRequestUpdate,
)

router = APIRouter(tags=["support"])

NEXT = {
    "open": {"in_progress", "resolved", "closed"},
    "in_progress": {"resolved", "closed"},
    "resolved": {"closed", "open"},
    "closed": set(),
}


def _out(record: SupportRequest, principal: Principal) -> SupportRequestOut:
    """The one place the internal note is dropped for a portal caller."""
    return SupportRequestOut(
        id=record.id,
        client_id=record.client_id,
        subject=record.subject,
        body=record.body,
        status=record.status,
        opened_by=record.opened_by,
        opened_by_client_user=record.opened_by_client_user,
        client_note=record.client_note,
        internal_note=record.internal_note if principal.corporate_scope else None,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _get(db: Session, principal: Principal, request_id: uuid.UUID) -> SupportRequest:
    record = db.get(SupportRequest, request_id)
    if record is None:
        raise NotFound("support request not found")
    ensure_tenant_access(principal, record.client_id)
    return record


@router.post(
    "/clients/{client_id}/support-requests", response_model=SupportRequestOut, status_code=201
)
def open_support_request(
    client_id: uuid.UUID,
    payload: SupportRequestCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> SupportRequestOut:
    """Open a ticket. A portal caller can only open one for their own client."""
    ensure_tenant_access(principal, client_id)
    now = datetime.now(timezone.utc)
    record = SupportRequest(
        client_id=client_id,
        subject=payload.subject,
        body=payload.body,
        status="open",
        opened_by=principal.user_id,
        opened_by_client_user=not principal.corporate_scope,
        created_at=now,
        updated_at=now,
    )
    db.add(record)
    db.flush()
    audit.record(
        db,
        event_type="support.request_opened",
        entity_type="support_request",
        entity_id=record.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary="support ticket opened",
        payload={"from_client": not principal.corporate_scope},
    )
    return _out(record, principal)


@router.get("/clients/{client_id}/support-requests", response_model=list[SupportRequestOut])
def list_support_requests(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> list[SupportRequestOut]:
    ensure_tenant_access(principal, client_id)
    rows = db.execute(
        select(SupportRequest)
        .where(SupportRequest.client_id == client_id)
        .order_by(SupportRequest.created_at.desc())
    ).scalars()
    return [_out(row, principal) for row in rows]


@router.get("/support-requests/{request_id}", response_model=SupportRequestOut)
def get_support_request(
    request_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> SupportRequestOut:
    return _out(_get(db, principal, request_id), principal)


@router.post("/support-requests/{request_id}/update", response_model=SupportRequestOut)
def update_support_request(
    request_id: uuid.UUID,
    payload: SupportRequestUpdate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> SupportRequestOut:
    """Move the status, or add a note.

    The internal note is corporate-only: a portal caller that sends one is
    refused rather than silently ignored, because a note they believe is
    internal but which is visible is worse than no note.
    """
    record = _get(db, principal, request_id)
    if payload.internal_note is not None and not principal.corporate_scope:
        raise ValidationFailure(
            "an internal note is corporate-only; a portal caller cannot write one",
            details={"field": "internal_note"},
        )
    if payload.status is not None:
        if payload.status not in STATUSES:
            raise ValidationFailure(
                "unknown support status", details={"allowed": list(STATUSES)}
            )
        if payload.status == record.status:
            raise Conflict("the ticket is already in that status")
        if payload.status not in NEXT.get(record.status, set()):
            raise ValidationFailure(
                f"a ticket cannot move from {record.status} to {payload.status}",
                details={"from": record.status, "allowed": sorted(NEXT.get(record.status, set()))},
            )
        previous = record.status
        record.status = payload.status
        audit.record(
            db,
            event_type="support.status_changed",
            entity_type="support_request",
            entity_id=record.id,
            tenant_id=record.client_id,
            actor_user_id=principal.user_id,
            summary=f"support ticket {previous} -> {payload.status}",
            payload={"from": previous, "to": payload.status},
        )
    if payload.client_note is not None:
        record.client_note = payload.client_note
    if payload.internal_note is not None:
        record.internal_note = payload.internal_note
    record.updated_at = datetime.now(timezone.utc)
    db.flush()
    return _out(record, principal)
