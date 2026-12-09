"""Staging-to-journal promotion (TIS-001 Part 21 F).

Founder decision 2026-12-09: a prepared transaction becomes a journal draft and
nothing more. The promotion never posts, and it never guesses an account code.

The approved mapping key is client_id + entity_id + transaction_type +
proposed_account_code + currency_code, with the debit and credit accounts named
explicitly on the same rule (founder decision 2026-12-09, migration 0031). A rule
answers only when it is approved and its accounts are still in that client's
chart; a missing rule is a data gap, not a mechanism failure, so it goes to the
human exception queue instead of being guessed.
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import MappingRequired, RuleViolation, ValidationFailure
from app.modules.finance.models import (
    AccountCodeMapping,
    ClientAccount,
    JournalDraft,
    JournalDraftLine,
    TransactionStaging,
)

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


def chart_account(db: Session, client_id, entity_id, account_code: str):
    """The chart row that validates this code, entity-specific first.

    Founder decision 2026-12-09: a row with no entity means the account is
    available to every legal entity of the client, and an entity-specific row
    takes precedence when both exist. Sorting on ``entity_id IS NULL`` puts the
    specific row first.
    """
    return db.execute(
        select(ClientAccount)
        .where(
            ClientAccount.client_id == client_id,
            ClientAccount.account_code == account_code,
            or_(ClientAccount.entity_id.is_(None), ClientAccount.entity_id == entity_id),
        )
        .order_by(ClientAccount.entity_id.is_(None))
        .limit(1)
    ).scalars().first()


def account_in_chart(db: Session, client_id, entity_id, account_code: str) -> bool:
    """Is this code in the client's chart, for this entity or for all of them?"""
    return chart_account(db, client_id, entity_id, account_code) is not None


def missing_from_chart(db: Session, client_id, entity_id, codes) -> list[str]:
    """Every code that the chart does not hold, in the order it was asked for.

    All three codes are checked, not only the two that are posted: a rule whose
    proposed code is not in the chart would match transactions FO-05 could not
    legitimately have proposed.
    """
    missing: list[str] = []
    for code in codes:
        if code in missing:
            continue
        if not account_in_chart(db, client_id, entity_id, code):
            missing.append(code)
    return missing


def resolve(db: Session, staging: TransactionStaging) -> ResolvedMapping | None:
    """The approved rule for this exact key, or None.

    Resolution order is the founder's, and there is nothing else: a
    currency-specific rule beats the general one, an unapproved rule answers
    nothing, and a rule whose account has left the client's chart raises rather
    than posting to a code that may not exist.
    """
    if staging.requires_distribution:
        raise MappingRequired(
            "this transaction needs a distribution across several accounts; a mapping rule "
            "names one debit and one credit, so it goes to the human exception queue"
        )
    if staging.client_id is None or staging.entity_id is None:
        return None
    if not staging.transaction_type or not staging.proposed_account_code:
        return None

    rules = list(
        db.execute(
            select(AccountCodeMapping).where(
                AccountCodeMapping.client_id == staging.client_id,
                AccountCodeMapping.entity_id == staging.entity_id,
                AccountCodeMapping.transaction_type == staging.transaction_type,
                AccountCodeMapping.proposed_account_code == staging.proposed_account_code,
                AccountCodeMapping.status == "approved",
                or_(
                    AccountCodeMapping.currency_code.is_(None),
                    AccountCodeMapping.currency_code == staging.currency,
                ),
            )
        ).scalars()
    )
    if not rules:
        return None

    specific = [rule for rule in rules if rule.currency_code is not None]
    chosen = specific or rules
    if len(chosen) > 1:
        raise MappingConflict(
            "two approved rules answer this key: " + ", ".join(str(rule.id) for rule in chosen)
        )
    rule = chosen[0]

    missing = missing_from_chart(
        db,
        rule.client_id,
        rule.entity_id,
        (rule.proposed_account_code, rule.debit_account_code, rule.credit_account_code),
    )
    if missing:
        raise RuleViolation(
            "the approved rule names accounts that are not in this client's chart of accounts",
            details={"rule_id": str(rule.id), "missing_accounts": missing},
        )

    return ResolvedMapping(
        client_id=str(rule.client_id),
        legal_entity_id=str(rule.entity_id),
        transaction_type=rule.transaction_type,
        proposed_account_code=rule.proposed_account_code,
        debit_account_code=rule.debit_account_code,
        credit_account_code=rule.credit_account_code,
        rule_id=str(rule.id),
    )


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
