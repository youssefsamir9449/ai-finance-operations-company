"""Staging-to-journal promotion (TIS-001 Part 21 F).

A prepared transaction becomes a balanced journal draft here. The promotion is
deterministic and calls no model: every account code comes from
``finance.account_code_mappings``, which ships empty because no reference
document states a chart of accounts for any client.

When a mapping is missing the promotion refuses and says which side is missing.
It never guesses a code, and it never picks between two competing rules: an
ambiguous mapping is refused as well.

Resolution order, most specific first: this client and this currency, this
client only, this currency only, then the rule that applies to everyone. The
debit and the credit rule for one key always come from the same level, so a
pair is never assembled from two different rules.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import RuleViolation
from app.modules.finance.models import (
    AccountCodeMapping,
    JournalDraft,
    JournalDraftLine,
    TransactionStaging,
)

# The fields of a prepared transaction a mapping may be keyed on. Both exist in
# DBI-001 Part 12; which one the founder wants is an open question.
SOURCE_FIELDS = ("proposed_account_code", "transaction_type")

SPECIFICITY = ((True, True), (True, False), (False, True), (False, False))

ZERO = Decimal("0")


@dataclass
class ResolvedMapping:
    source_field: str
    source_value: str
    client_specific: bool
    currency_specific: bool
    debit_account_code: str
    credit_account_code: str


def candidates(staging: TransactionStaging) -> list[tuple[str, str]]:
    """Every (field, value) pair this transaction could be keyed on."""
    pairs: list[tuple[str, str]] = []
    if staging.proposed_account_code:
        pairs.append(("proposed_account_code", staging.proposed_account_code))
    if staging.transaction_type:
        pairs.append(("transaction_type", staging.transaction_type))
    return pairs


def _rule(
    db: Session,
    staging: TransactionStaging,
    field: str,
    value: str,
    side: str,
    client_specific: bool,
    currency_specific: bool,
) -> AccountCodeMapping | None:
    statement = select(AccountCodeMapping).where(
        AccountCodeMapping.source_field == field,
        AccountCodeMapping.source_value == value,
        AccountCodeMapping.side == side,
        AccountCodeMapping.client_id == (staging.client_id if client_specific else None),
        AccountCodeMapping.currency == (staging.currency if currency_specific else None),
    )
    return db.execute(statement).scalars().first()


def resolve(db: Session, staging: TransactionStaging) -> ResolvedMapping:
    pairs = candidates(staging)
    if not pairs:
        raise RuleViolation(
            "the prepared transaction names nothing to map: it has no proposed account code and no transaction type",
            details={"transaction_draft_id": str(staging.id)},
        )

    resolved: list[ResolvedMapping] = []
    missing: dict[str, list[str]] = {}
    for field, value in pairs:
        found = False
        for client_specific, currency_specific in SPECIFICITY:
            debit = _rule(db, staging, field, value, "debit", client_specific, currency_specific)
            credit = _rule(db, staging, field, value, "credit", client_specific, currency_specific)
            if debit is not None and credit is not None:
                resolved.append(
                    ResolvedMapping(
                        source_field=field,
                        source_value=value,
                        client_specific=client_specific,
                        currency_specific=currency_specific,
                        debit_account_code=debit.account_code,
                        credit_account_code=credit.account_code,
                    )
                )
                found = True
                break
        if not found:
            sides = [
                side
                for side in ("debit", "credit")
                if not any(
                    _rule(db, staging, field, value, side, cs, curs)
                    for cs, curs in SPECIFICITY
                )
            ]
            missing[f"{field}={value}"] = sides

    if not resolved:
        configured = db.execute(select(func.count()).select_from(AccountCodeMapping)).scalar()
        raise RuleViolation(
            "no account-code mapping exists for this prepared transaction; the promotion does not guess a code",
            details={
                "missing_sides": missing,
                "client_id": str(staging.client_id),
                "currency": staging.currency,
                "mappings_configured": configured,
            },
        )

    distinct = {(row.debit_account_code, row.credit_account_code) for row in resolved}
    if len(distinct) > 1:
        raise RuleViolation(
            "the mapping is ambiguous: more than one key of this transaction resolves to a different pair of accounts",
            details={
                "candidates": [
                    {
                        "key": f"{row.source_field}={row.source_value}",
                        "debit": row.debit_account_code,
                        "credit": row.credit_account_code,
                    }
                    for row in resolved
                ]
            },
        )
    return resolved[0]


def promote(db: Session, staging: TransactionStaging) -> tuple[JournalDraft, ResolvedMapping]:
    """Build the balanced journal draft for one prepared transaction."""
    amount = staging.amount
    if amount is None or amount <= ZERO:
        raise RuleViolation(
            "a prepared transaction needs a positive amount before it can become an entry",
            details={"transaction_draft_id": str(staging.id), "amount": str(amount)},
        )
    if not staging.currency:
        raise RuleViolation(
            "a prepared transaction needs a currency before it can become an entry",
            details={"transaction_draft_id": str(staging.id)},
        )

    mapping = resolve(db, staging)
    draft = JournalDraft(
        client_id=staging.client_id,
        entity_id=staging.entity_id,
        engagement_id=staging.engagement_id,
        task_id=staging.task_id,
        journal_reference=staging.reference_number,
        journal_date=staging.transaction_date,
        accounting_period=staging.accounting_period,
        description=staging.description,
        currency=staging.currency,
        total_debits=amount,
        total_credits=amount,
        journal_status="draft",
        created_at=datetime.now(timezone.utc),
    )
    db.add(draft)
    db.flush()

    sides = (("debit", mapping.debit_account_code), ("credit", mapping.credit_account_code))
    for number, (side, account_code) in enumerate(sides, start=1):
        db.add(
            JournalDraftLine(
                client_id=staging.client_id,
                journal_draft_id=draft.id,
                line_number=number,
                account_code=account_code,
                description=staging.description,
                debit_amount=amount if side == "debit" else None,
                credit_amount=amount if side == "credit" else None,
                currency=staging.currency,
                # The evidence the prepared transaction carried follows it into
                # the entry (Part 21 F: journal drafts are linked to evidence).
                source_reference=staging.document_id,
            )
        )
    staging.journal_draft_id = draft.id
    db.flush()
    return draft, mapping
