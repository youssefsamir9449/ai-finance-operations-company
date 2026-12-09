"""Finance API: journal drafts and reconciliations (DBI-001 Part 12).

The rules live in ``service``; this layer scopes every call to one client and
records the audit event.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import ensure_tenant_access, require
from app.core.exceptions import NotFound
from app.modules.audit import service as audit
from app.modules.clients.models import Client
from app.modules.finance import service
from app.modules.finance.models import (
    JournalDraft,
    JournalDraftLine,
    ReconciliationItem,
    ReconciliationRun,
)
from app.modules.finance.schemas import (
    JournalDraftCreate,
    JournalDraftOut,
    JournalLineOut,
    ReconciliationCreate,
    ReconciliationItemIn,
    ReconciliationItemOut,
    ReconciliationOut,
)
from app.modules.identity.provider import Principal

router = APIRouter(tags=["finance"])


def _client(db: Session, client_id: uuid.UUID, principal: Principal) -> Client:
    client = db.get(Client, client_id)
    if client is None:
        raise NotFound("client not found")
    ensure_tenant_access(principal, client_id)
    return client


def _draft(db: Session, draft_id: uuid.UUID, principal: Principal) -> JournalDraft:
    draft = db.get(JournalDraft, draft_id)
    if draft is None:
        raise NotFound("journal draft not found")
    ensure_tenant_access(principal, draft.client_id)
    return draft


def _run(db: Session, run_id: uuid.UUID, principal: Principal) -> ReconciliationRun:
    run = db.get(ReconciliationRun, run_id)
    if run is None:
        raise NotFound("reconciliation not found")
    ensure_tenant_access(principal, run.client_id)
    return run


def _draft_out(db: Session, draft: JournalDraft) -> JournalDraftOut:
    lines = db.execute(
        select(JournalDraftLine)
        .where(JournalDraftLine.journal_draft_id == draft.id)
        .order_by(JournalDraftLine.line_number)
    ).scalars()
    payload = JournalDraftOut.model_validate(draft)
    payload.lines = [JournalLineOut.model_validate(line) for line in lines]
    return payload


def _run_out(db: Session, run: ReconciliationRun) -> ReconciliationOut:
    items = db.execute(
        select(ReconciliationItem)
        .where(ReconciliationItem.reconciliation_run_id == run.id)
        .order_by(ReconciliationItem.id)
    ).scalars()
    payload = ReconciliationOut.model_validate(run)
    payload.items = [ReconciliationItemOut.model_validate(item) for item in items]
    return payload


@router.get("/clients/{client_id}/journal-drafts", response_model=list[JournalDraftOut])
def list_journal_drafts(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> list[JournalDraftOut]:
    _client(db, client_id, principal)
    drafts = db.execute(
        select(JournalDraft).where(JournalDraft.client_id == client_id).order_by(JournalDraft.created_at)
    ).scalars()
    return [_draft_out(db, draft) for draft in drafts]


@router.post("/clients/{client_id}/journal-drafts", response_model=JournalDraftOut, status_code=201)
def create_journal_draft(
    client_id: uuid.UUID,
    payload: JournalDraftCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> JournalDraftOut:
    _client(db, client_id, principal)
    draft = service.build_journal_draft(db, client_id, payload)
    audit.record(
        db,
        event_type="journal_draft.created",
        entity_type="journal_draft",
        entity_id=draft.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary=f"journal draft {draft.journal_reference} created",
        payload={"lines": len(payload.lines), "total_debits": str(draft.total_debits)},
    )
    return _draft_out(db, draft)


@router.get("/journal-drafts/{draft_id}", response_model=JournalDraftOut)
def get_journal_draft(
    draft_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> JournalDraftOut:
    return _draft_out(db, _draft(db, draft_id, principal))


@router.get("/clients/{client_id}/reconciliations", response_model=list[ReconciliationOut])
def list_reconciliations(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> list[ReconciliationOut]:
    _client(db, client_id, principal)
    runs = db.execute(
        select(ReconciliationRun)
        .where(ReconciliationRun.client_id == client_id)
        .order_by(ReconciliationRun.period_start)
    ).scalars()
    return [_run_out(db, run) for run in runs]


@router.post(
    "/clients/{client_id}/reconciliations", response_model=ReconciliationOut, status_code=201
)
def create_reconciliation(
    client_id: uuid.UUID,
    payload: ReconciliationCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> ReconciliationOut:
    _client(db, client_id, principal)
    run = ReconciliationRun(
        client_id=client_id, status="in_progress", **payload.model_dump()
    )
    db.add(run)
    db.flush()
    audit.record(
        db,
        event_type="reconciliation.created",
        entity_type="reconciliation_run",
        entity_id=run.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary=f"{run.reconciliation_type} reconciliation started",
    )
    return _run_out(db, run)


@router.post(
    "/reconciliations/{run_id}/items", response_model=ReconciliationItemOut, status_code=201
)
def add_reconciliation_item(
    run_id: uuid.UUID,
    payload: ReconciliationItemIn,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> ReconciliationItem:
    run = _run(db, run_id, principal)
    item = service.add_item(db, run, payload)
    audit.record(
        db,
        event_type="reconciliation.item_added",
        entity_type="reconciliation_run",
        entity_id=run.id,
        tenant_id=run.client_id,
        actor_user_id=principal.user_id,
        summary=f"item {item.match_status} added to the reconciliation",
    )
    return item


@router.get("/reconciliations/{run_id}", response_model=ReconciliationOut)
def get_reconciliation(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> ReconciliationOut:
    return _run_out(db, _run(db, run_id, principal))


@router.post("/reconciliations/{run_id}/complete", response_model=ReconciliationOut)
def complete_reconciliation(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> ReconciliationOut:
    run = _run(db, run_id, principal)
    service.complete(db, run)
    audit.record(
        db,
        event_type="reconciliation.completed",
        entity_type="reconciliation_run",
        entity_id=run.id,
        tenant_id=run.client_id,
        actor_user_id=principal.user_id,
        summary=f"reconciliation completed with difference {run.difference}",
    )
    return _run_out(db, run)
