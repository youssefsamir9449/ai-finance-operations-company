"""Reporting API: review and delivery states, and verifiable posting confirmations.

TIS-001 Part 21 F asks that "reports have review and delivery states" and that
"posting confirmations are verifiable". This module is that claim in code.

Two separate fields, never one enum (Founder decision, 2026-12-09). The column
names come from the build pack and are kept:

* review - ``finance.reporting_runs.validation_status``, exposed as the review
  state: ``draft`` -> ``pending_review`` -> ``validated`` or ``rejected``. A
  rejected report stays unreleasable until it is corrected and re-reviewed.
* delivery - ``release_status``, exposed as the delivery state: ``draft`` ->
  ``released``.

The two are not the same statement. ``validated`` means the report passed
technical and quality review; it is not final approval. Release stays
conditional on the recorded approvals of whoever holds that authority, so a
validated report is still unreleased until those approvals exist.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import ensure_tenant_access, require
from app.core.approvals import approved_request
from app.core.exceptions import Conflict, NotFound, RuleViolation
from app.modules.approvals.models import ApprovalRequest, ApprovalStatus
from app.modules.audit import service as audit
from app.modules.finance.models import JournalDraft, JournalDraftLine, ReportingRun
from app.modules.identity.provider import Principal

router = APIRouter(tags=["reporting"])

# Review (finance.reporting_runs.validation_status)
REVIEW_DRAFT = "draft"
PENDING_REVIEW = "pending_review"
VALIDATED = "validated"
REJECTED = "rejected"
# Delivery (finance.reporting_runs.release_status)
DELIVERY_DRAFT = "draft"
RELEASED = "released"

VALIDATED_IS_NOT_APPROVAL = (
    "validated means the report passed technical and quality review; it is not final approval, "
    "and release needs the recorded approvals of whoever holds that authority"
)


class ReportingRunCreate(BaseModel):
    report_type: str = Field(min_length=1, max_length=100)
    reporting_period: date | None = None
    reporting_currency: str | None = Field(default=None, min_length=3, max_length=3)
    entity_id: uuid.UUID | None = None
    source_closing_period_id: uuid.UUID | None = None
    calculation_data: dict | None = None


class ReportingRunOut(BaseModel):
    """One report as the API shows it.

    The database columns keep the names the build pack gives them
    (``validation_status`` and ``release_status``). This model is the single
    place those two columns are translated to the API's ``review_status`` and
    ``publication_status``; no other module exposes the column names, and nothing
    exposes both pairs. See ``docs/api-contracts.md`` and
    ``docs/data-dictionary.md``.
    """

    id: uuid.UUID
    client_id: uuid.UUID | None
    entity_id: uuid.UUID | None
    reporting_period: date | None
    report_type: str | None
    reporting_currency: str | None
    review_status: str | None
    publication_status: str | None
    document_id: uuid.UUID | None
    created_at: datetime | None
    released_at: datetime | None


def _out(run: ReportingRun) -> ReportingRunOut:
    """The one translation from the two columns to the two API fields.

    ``release_status`` is exposed as ``publication_status``: the column name is
    kept as the build pack has it, and the API name says what the act actually
    is. ``released`` means the report was issued inside the system; it does not
    mean the client received it. Sending is a separate, unbuilt step.
    """
    return ReportingRunOut(
        id=run.id,
        client_id=run.client_id,
        entity_id=run.entity_id,
        reporting_period=run.reporting_period,
        report_type=run.report_type,
        reporting_currency=run.reporting_currency,
        review_status=run.validation_status,
        publication_status=run.release_status,
        document_id=run.document_id,
        created_at=run.created_at,
        released_at=run.released_at,
    )


class ValidationUpdate(BaseModel):
    status: str = Field(pattern="^(validated|rejected)$")
    reason: str | None = Field(default=None, max_length=1000)


class ReleaseRequest(BaseModel):
    approval_request_id: uuid.UUID
    document_id: uuid.UUID | None = None


def _client(db: Session, client_id: uuid.UUID, principal: Principal) -> None:
    ensure_tenant_access(principal, client_id)


def _run(db: Session, run_id: uuid.UUID, principal: Principal) -> ReportingRun:
    run = db.get(ReportingRun, run_id)
    if run is None:
        raise NotFound("reporting run not found")
    if run.client_id is not None:
        ensure_tenant_access(principal, run.client_id)
    return run


@router.get("/clients/{client_id}/reporting-runs", response_model=list[ReportingRunOut])
def list_reporting_runs(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> list[ReportingRunOut]:
    _client(db, client_id, principal)
    return [
        _out(run)
        for run in db.execute(
            select(ReportingRun)
            .where(ReportingRun.client_id == client_id)
            .order_by(ReportingRun.created_at)
        ).scalars()
    ]


@router.post("/clients/{client_id}/reporting-runs", response_model=ReportingRunOut, status_code=201)
def create_reporting_run(
    client_id: uuid.UUID,
    payload: ReportingRunCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:prepare")),
) -> ReportingRunOut:
    _client(db, client_id, principal)
    run = ReportingRun(
        client_id=client_id,
        entity_id=payload.entity_id,
        reporting_period=payload.reporting_period,
        report_type=payload.report_type,
        reporting_currency=payload.reporting_currency,
        source_closing_period_id=payload.source_closing_period_id,
        calculation_data=payload.calculation_data,
        validation_status=REVIEW_DRAFT,
        release_status=DELIVERY_DRAFT,
        created_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()
    audit.record(
        db,
        event_type="reporting_run.created",
        entity_type="reporting_run",
        entity_id=run.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary=f"reporting run {payload.report_type} created",
    )
    return _out(run)


@router.get("/reporting-runs/{run_id}", response_model=ReportingRunOut)
def get_reporting_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> ReportingRunOut:
    return _out(_run(db, run_id, principal))


@router.post("/reporting-runs/{run_id}/submit-review", response_model=ReportingRunOut)
def submit_for_review(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> ReportingRunOut:
    """Send a report for review: draft, or a rejected report being re-reviewed."""
    run = _run(db, run_id, principal)
    if run.release_status == RELEASED:
        raise Conflict("a released report cannot go back for review")
    if run.validation_status == PENDING_REVIEW:
        raise Conflict("this report is already awaiting review")
    if run.validation_status == VALIDATED:
        raise Conflict("this report is already validated")
    run.validation_status = PENDING_REVIEW
    db.flush()
    audit.record(
        db,
        event_type="reporting_run.submitted_for_review",
        entity_type="reporting_run",
        entity_id=run.id,
        tenant_id=run.client_id,
        actor_user_id=principal.user_id,
        summary="report submitted for review",
    )
    return _out(run)


@router.post("/reporting-runs/{run_id}/validate", response_model=ReportingRunOut)
def validate_reporting_run(
    run_id: uuid.UUID,
    payload: ValidationUpdate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> ReportingRunOut:
    run = _run(db, run_id, principal)
    if run.release_status == RELEASED:
        raise Conflict("a released report cannot be re-reviewed")
    if run.validation_status == PENDING_REVIEW:
        pass
    elif run.validation_status in (REVIEW_DRAFT, REJECTED):
        raise RuleViolation(
            "the report is not awaiting review; a report is validated or rejected only after it has been sent for review",
            details={"review_status": run.validation_status},
        )
    else:
        raise Conflict(
            f"this report is already {run.validation_status}",
            details={"review_status": run.validation_status},
        )
    run.validation_status = payload.status
    audit.record(
        db,
        event_type=f"reporting_run.{payload.status}",
        entity_type="reporting_run",
        entity_id=run.id,
        tenant_id=run.client_id,
        actor_user_id=principal.user_id,
        summary=f"reporting run {payload.status}",
        payload={"reason": payload.reason},
    )
    db.flush()
    return _out(run)


@router.post("/reporting-runs/{run_id}/release", response_model=ReportingRunOut)
def release_reporting_run(
    run_id: uuid.UUID,
    payload: ReleaseRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> ReportingRunOut:
    """Release a validated report to its client, behind an approved request."""
    run = _run(db, run_id, principal)
    if run.release_status == RELEASED:
        raise Conflict("this report has already been released")
    if run.validation_status != VALIDATED:
        raise RuleViolation(
            f"the report is not validated ({run.validation_status}); {VALIDATED_IS_NOT_APPROVAL}",
            details={"review_status": run.validation_status},
        )
    request = approved_request(
        db,
        payload.approval_request_id,
        target_type="reporting_run",
        target_id=run.id,
        action=f"a release ({VALIDATED_IS_NOT_APPROVAL})",
    )

    run.release_status = RELEASED
    run.released_at = datetime.now(timezone.utc)
    if payload.document_id is not None:
        run.document_id = payload.document_id
    audit.record(
        db,
        event_type="reporting_run.released",
        entity_type="reporting_run",
        entity_id=run.id,
        tenant_id=run.client_id,
        actor_user_id=principal.user_id,
        summary=f"reporting run released: {run.report_type}",
        payload={"approval_request_id": str(request.id)},
    )
    db.flush()
    return _out(run)


# ---------------------------------------------------------------------------
# Posting confirmation (TIS-001 Part 21 F: "Posting confirmations are
# verifiable"). The confirmation is a hash over the journal draft and its lines
# as stored, so a caller can keep the value and re-check it later: the same
# draft always produces the same hash, and any change to the draft changes it.
# ---------------------------------------------------------------------------


class PostingConfirmationOut(BaseModel):
    journal_draft_id: uuid.UUID
    posted: bool
    external_posting_id: str | None
    journal_status: str | None
    confirmation_hash: str
    verified_at: datetime


class PostingRecord(BaseModel):
    external_posting_id: str = Field(min_length=1, max_length=200)
    approval_request_id: uuid.UUID


def _confirmation_hash(draft: JournalDraft, lines: list[JournalDraftLine]) -> str:
    payload = {
        "journal_draft_id": str(draft.id),
        "client_id": str(draft.client_id),
        "journal_reference": draft.journal_reference,
        "journal_date": draft.journal_date.isoformat() if draft.journal_date else None,
        "currency": draft.currency,
        "total_debits": str(draft.total_debits),
        "total_credits": str(draft.total_credits),
        "lines": [
            {
                "line_number": line.line_number,
                "account_code": line.account_code,
                "debit": str(line.debit_amount),
                "credit": str(line.credit_amount),
            }
            for line in sorted(lines, key=lambda line: (line.line_number or 0, str(line.id)))
        ],
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _draft(db: Session, draft_id: uuid.UUID, principal: Principal) -> JournalDraft:
    draft = db.get(JournalDraft, draft_id)
    if draft is None:
        raise NotFound("journal draft not found")
    if draft.client_id is not None:
        ensure_tenant_access(principal, draft.client_id)
    return draft


@router.get("/journal-drafts/{draft_id}/posting-confirmation", response_model=PostingConfirmationOut)
def posting_confirmation(
    draft_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:read")),
) -> PostingConfirmationOut:
    draft = _draft(db, draft_id, principal)
    lines = list(
        db.execute(select(JournalDraftLine).where(JournalDraftLine.journal_draft_id == draft.id)).scalars()
    )
    return PostingConfirmationOut(
        journal_draft_id=draft.id,
        posted=draft.external_posting_id is not None,
        external_posting_id=draft.external_posting_id,
        journal_status=draft.journal_status,
        confirmation_hash=_confirmation_hash(draft, lines),
        verified_at=datetime.now(timezone.utc),
    )


@router.post("/journal-drafts/{draft_id}/posting-confirmation", response_model=PostingConfirmationOut)
def record_posting_confirmation(
    draft_id: uuid.UUID,
    payload: PostingRecord,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> PostingConfirmationOut:
    """Record the external posting reference. Posting is restricted: an approved
    approval request for this exact draft is required."""
    draft = _draft(db, draft_id, principal)
    request = approved_request(
        db,
        payload.approval_request_id,
        target_type="journal_draft",
        target_id=draft.id,
        action="a posting confirmation",
    )
    if draft.external_posting_id is not None and draft.external_posting_id != payload.external_posting_id:
        raise Conflict("this draft already carries a different posting reference")

    draft.external_posting_id = payload.external_posting_id
    draft.journal_status = "posted"
    audit.record(
        db,
        event_type="journal_draft.posted",
        entity_type="journal_draft",
        entity_id=draft.id,
        tenant_id=draft.client_id,
        actor_user_id=principal.user_id,
        summary=f"posting recorded: {payload.external_posting_id}",
        payload={"approval_request_id": str(request.id)},
    )
    db.flush()
    lines = list(
        db.execute(select(JournalDraftLine).where(JournalDraftLine.journal_draft_id == draft.id)).scalars()
    )
    return PostingConfirmationOut(
        journal_draft_id=draft.id,
        posted=True,
        external_posting_id=draft.external_posting_id,
        journal_status=draft.journal_status,
        confirmation_hash=_confirmation_hash(draft, lines),
        verified_at=datetime.now(timezone.utc),
    )
