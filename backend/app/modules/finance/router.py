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
from app.core.approvals import approved_request
from app.core.exceptions import Conflict, MappingRequired, NotFound, RuleViolation, ValidationFailure
from app.modules.audit import service as audit
from app.modules.clients.models import Client
from app.modules.documents.models import Document
from app.modules.exceptions.models import ExceptionRecord
from app.modules.finance import promotion, service
from app.modules.finance.models import (
    AccountCodeMapping,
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
    AccountCodeMappingIn,
    AccountCodeMappingOut,
    EvidenceDocumentOut,
    JournalLineEvidenceOut,
    MappingAppliedOut,
    PromotionOut,
    PromotionRequest,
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


# ---------------------------------------------------------------------------
# Account-code mappings (data, seeded empty) and the promotion
# ---------------------------------------------------------------------------


@router.get("/account-code-mappings", response_model=list[AccountCodeMappingOut])
def list_account_code_mappings(
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> list[AccountCodeMapping]:
    """The rules in force. Empty until someone supplies a chart of accounts."""
    return list(
        db.execute(
            select(AccountCodeMapping).order_by(
                AccountCodeMapping.source_field,
                AccountCodeMapping.source_value,
                AccountCodeMapping.side,
            )
        ).scalars()
    )


@router.post("/account-code-mappings", response_model=AccountCodeMappingOut, status_code=201)
def create_account_code_mapping(
    payload: AccountCodeMappingIn,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> AccountCodeMapping:
    """Record one mapping rule.

    The shape is fixed here and documented; the values are the founder's to
    supply. Nothing is seeded, and a rule that duplicates another at the same
    specificity is refused rather than silently shadowing it.
    """
    raise ValidationFailure(
        "the mapping table does not yet carry the approved composite key; rules cannot be recorded "
        "until the migration in docs/mapping-migration-proposal.md is approved",
        details={"required_key": ["client_id", "legal_entity_id", "transaction_type",
                                  "proposed_account_code"],
                 "required_accounts": ["debit_account_code", "credit_account_code"]},
    )


@router.get("/account-code-mappings", response_model=list[AccountCodeMappingOut])
def list_account_code_mappings(
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> list[AccountCodeMapping]:
    """The rules in force. Empty until someone supplies a chart of accounts."""
    return list(
        db.execute(
            select(AccountCodeMapping).order_by(
                AccountCodeMapping.source_field,
                AccountCodeMapping.source_value,
                AccountCodeMapping.side,
            )
        ).scalars()
    )


@router.post("/account-code-mappings", response_model=AccountCodeMappingOut, status_code=201)
def create_account_code_mapping(
    payload: AccountCodeMappingIn,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> AccountCodeMapping:
    """Record one mapping rule.

    The shape is fixed here and documented; the values are the founder's to
    supply. Nothing is seeded, and a rule that duplicates another at the same
    specificity is refused rather than silently shadowing it.
    """
    raise ValidationFailure(
        "the mapping table does not yet carry the approved composite key; rules cannot be recorded "
        "until the migration in docs/mapping-migration-proposal.md is approved",
        details={"required_key": ["client_id", "legal_entity_id", "transaction_type",
                                  "proposed_account_code"],
                 "required_accounts": ["debit_account_code", "credit_account_code"]},
    )


@router.post("/transaction-drafts/{draft_id}/promote", response_model=PromotionOut)
def promote_transaction_draft(
    draft_id: uuid.UUID,
    payload: PromotionRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> PromotionOut:
    """Turn a prepared transaction into a balanced journal draft.

    A controlled action: it needs an approved approval request that names this
    prepared transaction, it runs once per draft, and every account code comes
    from the mapping table.
    """
    staging = _transaction(db, draft_id, principal)
    if staging.journal_draft_id is not None:
        raise Conflict(
            "this prepared transaction has already been promoted",
            details={"journal_draft_id": str(staging.journal_draft_id)},
        )
    approved_request(
        db,
        payload.approval_request_id,
        target_type="transaction_staging",
        target_id=staging.id,
        action="a promotion",
    )

    try:
        draft, mapping = promotion.promote(db, staging)
    except MappingRequired as gap:
        # Record the transaction, mark it, and queue it. Nothing is dropped and
        # no entry is created.
        staging.transaction_status = promotion.MAPPING_REQUIRED
        record = ExceptionRecord(
            client_id=staging.client_id,
            category="mapping_required",
            severity="medium",
            status="open",
            description=(
                "Prepared transaction needs an approved account mapping: "
                f"transaction_type={staging.transaction_type}, "
                f"proposed_account_code={staging.proposed_account_code}"
            ),
            financial_impact=staging.amount,
            currency=staging.currency,
        )
        db.add(record)
        db.flush()
        audit.record(
            db,
            event_type="transaction_draft.mapping_required",
            entity_type="transaction_staging",
            entity_id=staging.id,
            tenant_id=staging.client_id,
            actor_user_id=principal.user_id,
            summary="no approved mapping; queued as an exception",
            payload={"exception_id": str(record.id)},
        )
        # The refusal is the outcome, so the record of it has to survive the
        # error: commit the queued transaction and its exception before raising.
        db.commit()
        raise MappingRequired(
            gap.message,
            details={**gap.details, "exception_id": str(record.id),
                     "transaction_status": promotion.MAPPING_REQUIRED},
        ) from None
    audit.record(
        db,
        event_type="transaction_draft.promoted",
        entity_type="transaction_staging",
        entity_id=staging.id,
        tenant_id=staging.client_id,
        actor_user_id=principal.user_id,
        summary=f"promoted to journal draft {draft.id}",
        payload={
            "journal_draft_id": str(draft.id),
            "approval_request_id": str(payload.approval_request_id),
            "mapping": {
                "client_id": mapping.client_id,
                "legal_entity_id": mapping.legal_entity_id,
                "transaction_type": mapping.transaction_type,
                "proposed_account_code": mapping.proposed_account_code,
                "debit_account_code": mapping.debit_account_code,
                "credit_account_code": mapping.credit_account_code,
                "rule_id": str(mapping.rule_id) if mapping.rule_id else None,
            },
            "transaction_status": staging.transaction_status,
        },
    )
    lines = list(
        db.execute(
            select(JournalDraftLine)
            .where(JournalDraftLine.journal_draft_id == draft.id)
            .order_by(JournalDraftLine.line_number)
        ).scalars()
    )
    return PromotionOut(
        transaction_draft_id=staging.id,
        journal_draft_id=draft.id,
        journal_reference=draft.journal_reference,
        mapping=MappingAppliedOut(**mapping.__dict__),
        lines=[JournalLineOut.model_validate(line) for line in lines],
    )
