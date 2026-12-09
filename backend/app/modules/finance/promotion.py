"""Staging-to-journal promotion (TIS-001 Part 21 F).

Founder decision 2026-12-09: a prepared transaction becomes a journal draft and
nothing more. The promotion never posts, and it never guesses an account code.

The approved mapping key is client_id + legal_entity_id + transaction_type +
proposed_account_code, with the debit and credit accounts named explicitly on
the same rule. The mapping table does not carry those columns yet: reshaping it
is a migration the founder has to approve (``docs/mapping-migration-proposal.md``).
Until it exists, ``resolve`` returns nothing and every promotion goes to the
human exception queue - a missing rule is a data gap, not a mechanism failure.
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.exceptions import MappingRequired, RuleViolation, ValidationFailure
from app.modules.finance.models import JournalDraft, JournalDraftLine, TransactionStaging

ZERO = __import__("decimal").Decimal("0")

STAGED = "staged"
MAPPING_REQUIRED = "mapping_required"
READY_FOR_PROMOTION = "ready_for_promotion"
PROMOTED = "promoted"


@dataclass
class ResolvedMapping:
    client_id: str
    legal_entity_id: str | None
    transaction_type: str
    proposed_account_code: str
    debit_account_code: str
    credit_account_code: str
    rule_id: str | None = None


class MappingConflict(Exception):
    """Two approved rules answer the same key with different accounts."""


def resolve(db: Session, staging: TransactionStaging) -> ResolvedMapping | None:
    """The approved rule for this exact key, or None.

    Deliberately no fallback: a rule keyed on transaction_type alone is not a
    match, and there is no default account. The table that would answer this is
    pending the migration in docs/mapping-migration-proposal.md, so today this
    returns None and the transaction is queued for a human.
    """
    return None


def promote(db: Session, staging: TransactionStaging) -> tuple[JournalDraft, ResolvedMapping]:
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

    try:
        mapping = resolve(db, staging)
    except MappingConflict as conflict:
        raise ValidationFailure(
            "the classification conflicts: two approved rules answer this key differently",
            details={"reason": str(conflict)},
        ) from None
    if mapping is None:
        raise MappingRequired(
            "no approved mapping rule covers this transaction; it is queued for a human, "
            "not guessed onto a suspense account and not rejected",
            details={
                "key": {
                    "client_id": str(staging.client_id),
                    "legal_entity_id": str(staging.entity_id) if staging.entity_id else None,
                    "transaction_type": staging.transaction_type,
                    "proposed_account_code": staging.proposed_account_code,
                }
            },
        )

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
        # A draft and only a draft: posting is a separate, later approval.
        journal_status="draft",
        created_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
    )
    db.add(draft)
    db.flush()

    for number, (side, account_code) in enumerate(
        (("debit", mapping.debit_account_code), ("credit", mapping.credit_account_code)), start=1
    ):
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
                source_reference=staging.document_id,
            )
        )
    staging.journal_draft_id = draft.id
    staging.transaction_status = PROMOTED
    db.flush()
    return draft, mapping
