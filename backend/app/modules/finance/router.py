"""Finance API: journal drafts and reconciliations (DBI-001 Part 12).

The rules live in ``service``; this layer scopes every call to one client and
records the audit event.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import ensure_tenant_access, require
from app.core.exceptions import NotFound, RuleViolation
from app.modules.audit import service as audit
from app.modules.clients.models import Client
from app.modules.documents.models import Document
from app.modules.finance import service
from app.modules.finance.models import (
    JournalDraft,
    JournalDraftLine,
    ReconciliationItem,
    ReconciliationRun,
    TransactionStaging,
)
from app.modules.finance.schemas import (
    JournalDraftCreate,
    JournalDraftOut,
    JournalLineOut,
    ReconciliationCreate,
    ReconciliationItemIn,
    ReconciliationItemOut,
    ReconciliationOut,
    EvidenceDocumentOut,
    JournalLineEvidenceOut,
    TransactionDraftCreate,
    TransactionDraftOut,
    TransactionEvidenceLink,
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
    # TIS-001 Part 21 F: a journal draft is linked to evidence. Every reference a
    # line carries has to be a document of this same client.
    for line in payload.lines:
        if line.source_reference is not None:
            _evidence_document(db, line.source_reference, client_id)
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


# ---------------------------------------------------------------------------
# Prepared transactions (TIS-001 Part 21 F: "Transaction drafts can be created")
# ---------------------------------------------------------------------------


def _evidence_document(db: Session, document_id: uuid.UUID, client_id: uuid.UUID) -> Document:
    """A draft's evidence has to be a document of the same client (DBI-001 Part 17.1)."""
    document = db.get(Document, document_id)
    if document is None or document.client_id != client_id:
        raise NotFound("document not found")
    return document


def _transaction(db: Session, draft_id: uuid.UUID, principal: Principal) -> TransactionStaging:
    draft = db.get(TransactionStaging, draft_id)
    if draft is None:
        raise NotFound("transaction draft not found")
    ensure_tenant_access(principal, draft.client_id)
    return draft


@router.get("/clients/{client_id}/transaction-drafts", response_model=list[TransactionDraftOut])
def list_transaction_drafts(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> list[TransactionStaging]:
    _client(db, client_id, principal)
    return list(
        db.execute(
            select(TransactionStaging)
            .where(TransactionStaging.client_id == client_id)
            .order_by(TransactionStaging.created_at)
        ).scalars()
    )


@router.post("/clients/{client_id}/transaction-drafts", response_model=TransactionDraftOut, status_code=201)
def create_transaction_draft(
    client_id: uuid.UUID,
    payload: TransactionDraftCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:prepare")),
) -> TransactionStaging:
    """Prepare a transaction without posting it.

    The row is a draft: it holds what was extracted or keyed, and it is not a
    posted entry. ``transaction_status`` is left NULL because no reference
    document states the vocabulary of that column.
    """
    _client(db, client_id, principal)
    if payload.document_id is not None:
        _evidence_document(db, payload.document_id, client_id)

    draft = TransactionStaging(
        client_id=client_id,
        transaction_status=None,
        created_at=datetime.now(timezone.utc),
        **payload.model_dump(),
    )
    db.add(draft)
    db.flush()
    audit.record(
        db,
        event_type="transaction_draft.created",
        entity_type="transaction_staging",
        entity_id=draft.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary=f"transaction draft {draft.reference_number or draft.id} created",
        payload={"amount": str(draft.amount), "document_id": str(draft.document_id) if draft.document_id else None},
    )
    return draft


@router.get("/transaction-drafts/{draft_id}", response_model=TransactionDraftOut)
def get_transaction_draft(
    draft_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> TransactionStaging:
    return _transaction(db, draft_id, principal)


@router.post("/transaction-drafts/{draft_id}/evidence", response_model=TransactionDraftOut)
def link_transaction_evidence(
    draft_id: uuid.UUID,
    payload: TransactionEvidenceLink,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:prepare")),
) -> TransactionStaging:
    """Attach the document a prepared transaction came from."""
    draft = _transaction(db, draft_id, principal)
    if draft.client_id is None:
        raise RuleViolation("a transaction draft without a client cannot carry evidence")
    _evidence_document(db, payload.document_id, draft.client_id)
    previous = draft.document_id
    draft.document_id = payload.document_id
    db.flush()
    audit.record(
        db,
        event_type="transaction_draft.evidence_linked",
        entity_type="transaction_staging",
        entity_id=draft.id,
        tenant_id=draft.client_id,
        actor_user_id=principal.user_id,
        summary="evidence document linked",
        payload={
            "document_id": str(payload.document_id),
            "previous_document_id": str(previous) if previous else None,
        },
    )
    return draft


@router.get("/journal-drafts/{draft_id}/evidence", response_model=list[JournalLineEvidenceOut])
def journal_draft_evidence(
    draft_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> list[JournalLineEvidenceOut]:
    """Each line with the document it came from, or null when it carries none."""
    draft = _draft(db, draft_id, principal)
    lines = list(
        db.execute(
            select(JournalDraftLine)
            .where(JournalDraftLine.journal_draft_id == draft.id)
            .order_by(JournalDraftLine.line_number)
        ).scalars()
    )
    document_ids = {line.source_reference for line in lines if line.source_reference is not None}
    documents = {}
    if document_ids:
        documents = {
            document.id: document
            for document in db.execute(
                select(Document).where(Document.id.in_(document_ids))
            ).scalars()
        }
    return [
        JournalLineEvidenceOut(
            line_id=line.id,
            line_number=line.line_number,
            account_code=line.account_code,
            document=(
                EvidenceDocumentOut.model_validate(documents[line.source_reference])
                if line.source_reference in documents
                else None
            ),
        )
        for line in lines
    ]


@router.post("/journal-drafts/{draft_id}/lines/{line_id}/evidence", response_model=JournalLineOut)
def link_journal_line_evidence(
    draft_id: uuid.UUID,
    line_id: uuid.UUID,
    payload: TransactionEvidenceLink,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:prepare")),
) -> JournalDraftLine:
    """Point one journal line at the document that supports it."""
    draft = _draft(db, draft_id, principal)
    line = db.get(JournalDraftLine, line_id)
    if line is None or line.journal_draft_id != draft.id:
        raise NotFound("journal line not found")
    if draft.client_id is None:
        raise RuleViolation("a journal draft without a client cannot carry evidence")
    _evidence_document(db, payload.document_id, draft.client_id)

    previous = line.source_reference
    line.source_reference = payload.document_id
    db.flush()
    audit.record(
        db,
        event_type="journal_draft_line.evidence_linked",
        entity_type="journal_draft_line",
        entity_id=line.id,
        tenant_id=draft.client_id,
        actor_user_id=principal.user_id,
        summary="journal line evidence linked",
        payload={
            "journal_draft_id": str(draft.id),
            "document_id": str(payload.document_id),
            "previous_document_id": str(previous) if previous else None,
        },
    )
    return line
