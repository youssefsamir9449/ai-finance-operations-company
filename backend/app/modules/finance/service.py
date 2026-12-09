"""The finance rules DBI-001 states, kept in one place.

Part 12.3 and 17.3: a journal's totals are the sum of its lines and the draft
must balance, which a row-level CHECK cannot see, so the backend checks it
inside the same transaction that writes the lines. Part 17.2: a line may not
carry a debit and a credit at once. TIS-001 Part 22 F: a reconciliation keeps
its unmatched items, so nothing here deletes them.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import RuleViolation, ValidationFailure
from app.modules.finance.models import (
    JournalDraft,
    JournalDraftLine,
    ReconciliationItem,
    ReconciliationRun,
)
from app.modules.finance.schemas import JournalDraftCreate, ReconciliationItemIn

ZERO = Decimal("0")


def build_journal_draft(
    db: Session, client_id: uuid.UUID, payload: JournalDraftCreate
) -> JournalDraft:
    if not payload.lines:
        raise ValidationFailure("a journal draft needs at least one line")

    debits = ZERO
    credits = ZERO
    for line in payload.lines:
        debit = line.debit_amount or ZERO
        credit = line.credit_amount or ZERO
        if debit > ZERO and credit > ZERO:
            raise RuleViolation(
                "a journal line cannot carry a debit and a credit at once",
                details={"account_code": line.account_code},
            )
        if debit == ZERO and credit == ZERO:
            raise RuleViolation(
                "a journal line must carry a debit or a credit",
                details={"account_code": line.account_code},
            )
        debits += debit
        credits += credit

    if debits != credits:
        raise RuleViolation(
            "journal totals must equal the sum of the lines: debits and credits do not balance",
            details={"total_debits": str(debits), "total_credits": str(credits)},
        )

    draft = JournalDraft(
        client_id=client_id,
        journal_reference=payload.journal_reference,
        journal_date=payload.journal_date,
        accounting_period=payload.accounting_period,
        description=payload.description,
        currency=payload.currency,
        total_debits=debits,
        total_credits=credits,
        journal_status="draft",
        created_at=datetime.now(timezone.utc),
    )
    db.add(draft)
    db.flush()

    for number, line in enumerate(payload.lines, start=1):
        db.add(
            JournalDraftLine(
                client_id=client_id,
                journal_draft_id=draft.id,
                line_number=number,
                account_code=line.account_code,
                description=line.description,
                debit_amount=line.debit_amount,
                credit_amount=line.credit_amount,
                currency=line.currency or payload.currency,
                cost_center=line.cost_center,
                project_code=line.project_code,
                source_reference=line.source_reference,
            )
        )
    db.flush()
    return draft


def add_item(
    db: Session, run: ReconciliationRun, payload: ReconciliationItemIn
) -> ReconciliationItem:
    item = ReconciliationItem(
        client_id=run.client_id,
        reconciliation_run_id=run.id,
        source_transaction_reference=payload.source_transaction_reference,
        ledger_transaction_reference=payload.ledger_transaction_reference,
        amount=payload.amount,
        match_status=payload.match_status,
        match_reason=payload.match_reason,
        evidence_reference=payload.evidence_reference,
    )
    db.add(item)
    db.flush()
    return item


def complete(db: Session, run: ReconciliationRun) -> ReconciliationRun:
    if run.period_start and run.period_end and run.period_start > run.period_end:
        raise RuleViolation("the reconciliation period ends before it starts")
    run.difference = (run.source_balance or ZERO) - (run.book_balance or ZERO)
    run.status = "completed"
    run.completed_at = datetime.now(timezone.utc)
    db.flush()
    return run
