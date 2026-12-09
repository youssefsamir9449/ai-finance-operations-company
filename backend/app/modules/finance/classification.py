"""FO-05 Transaction Classification: a proposal, and never a posting.

Founder decision 2026-12-09. The classifier answers one question -- which account
in this client's chart does this transaction belong to -- and everything about it
is built so the answer can be refused:

* The model sits behind :class:`ClassificationProvider`. Swapping in the real
  model is a provider, not a redesign, and nothing else here changes.
* A proposal is validated against the client's chart before it is recorded. A
  code that is not in that chart is a refusal, not a fallback: no nearest match,
  no default account, no silent substitute.
* A transaction that needs a split across accounts is not one debit and one
  credit, so it leaves this path for the human exception queue with no proposal.
* The provenance is written with the proposal: which classifier proposed it, how
  confident it was, and the evidence it rested on.

A stubbed proposal is never called a classification. The stub's source names
itself, its evidence carries a stub marker, and it never moves a draft towards
promotion. What it proves is the wiring, the validation, the provenance and the
refusals; the live call is the one thing it cannot prove.
"""
from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.audit import service as audit
from app.modules.exceptions.models import ExceptionRecord
from app.modules.finance.models import TransactionStaging
from app.modules.finance.promotion import missing_from_chart

STUB_SOURCE = "stub:v0"


class ProposalRefused(Exception):
    """The classifier's answer cannot be recorded, and nothing is stored."""


class NoProviderConfigured(ProposalRefused):
    """No classifier is configured. A refusal, never a fallback."""


@dataclass(frozen=True)
class ClassificationRequest:
    """Everything the classifier is allowed to see about one transaction."""

    client_id: uuid.UUID | None
    entity_id: uuid.UUID | None
    transaction_type: str | None
    description: str | None
    amount: Decimal | None
    currency: str | None


@dataclass(frozen=True)
class Proposal:
    """What a classifier returns. An answer, not a decision."""

    account_code: str | None
    confidence: Decimal | None = None
    evidence: dict[str, Any] = field(default_factory=dict)
    requires_distribution: bool = False
    # Why the classifier could not propose anything, when it could not.
    reason: str | None = None


class ClassificationProvider(ABC):
    """Where the classification comes from. The only thing a model swap changes."""

    #: Recorded on the row as ``proposed_account_source``. It must say what
    #: actually produced the proposal, so a stub can never read as a model.
    name: str = "unset"

    @abstractmethod
    def propose(self, request: ClassificationRequest) -> Proposal:
        """Propose an account for one transaction."""


class StubClassificationProvider(ClassificationProvider):
    """A deterministic stand-in, for tests only.

    It decides nothing: the caller hands it the canned answer and it repeats it
    with a source and an evidence marker that say a stub produced it. That is the
    point -- the wiring and the refusals are provable without a model and without
    pretending one ran.
    """

    name = STUB_SOURCE

    def __init__(
        self,
        account_code: str | None = None,
        confidence: Decimal | None = Decimal("0.5000"),
        requires_distribution: bool = False,
        reason: str | None = None,
    ) -> None:
        self._code = account_code
        self._confidence = confidence
        self._split = requires_distribution
        self._reason = reason

    def propose(self, request: ClassificationRequest) -> Proposal:
        return Proposal(
            account_code=self._code,
            confidence=self._confidence,
            evidence={
                "stub": True,
                "note": "produced by the stub transport, not by a model",
                "transaction_type": request.transaction_type,
            },
            requires_distribution=self._split,
            reason=self._reason,
        )


def build_provider(settings=None) -> ClassificationProvider | None:
    """The classifier this deployment is configured for, or None.

    ``none`` is the default and it means what it says: no proposal is made. The
    stub is never selected by configuration -- tests construct it -- so a
    deployment cannot end up quietly recording stub output as a classification.
    """
    if settings is None:
        from app.core.config import settings as configured

        settings = configured
    choice = getattr(settings, "classification_provider", "none") or "none"
    if choice == "none":
        return None
    raise ValueError(f"unknown classification provider: {choice}")


@dataclass
class ClassificationOutcome:
    """What happened, in the caller's hands rather than inferred from the row."""

    recorded: bool
    account_code: str | None = None
    source: str | None = None
    confidence: Decimal | None = None
    requires_distribution: bool = False
    exception_id: uuid.UUID | None = None
    refusal: str | None = None


def classify(
    db: Session,
    staging: TransactionStaging,
    provider: ClassificationProvider | None,
    *,
    actor_user_id: uuid.UUID | None = None,
) -> ClassificationOutcome:
    """Propose an account for one staged transaction, and record the proposal.

    The order matters: the split check comes first because a split has no single
    account to propose, then the provider, then the chart validation. Every
    refusal stores nothing on the row and says why.
    """
    if staging.client_id is None:
        raise ProposalRefused("a transaction without a client has no chart to validate against")

    if staging.requires_distribution:
        return _route_to_exception_queue(db, staging, actor_user_id)

    if provider is None:
        raise NoProviderConfigured(
            "no classification provider is configured; nothing was proposed and nothing was stored"
        )

    proposal = provider.propose(
        ClassificationRequest(
            client_id=staging.client_id,
            entity_id=staging.entity_id,
            transaction_type=staging.transaction_type,
            description=staging.description,
            amount=staging.amount,
            currency=staging.currency,
        )
    )

    if proposal.requires_distribution:
        return _route_to_exception_queue(db, staging, actor_user_id)

    if not proposal.account_code:
        raise ProposalRefused(
            proposal.reason or "the classifier proposed no account, so nothing was recorded"
        )

    # The founder's rule: a code that is not in this client's chart is a refusal,
    # not a fallback. Nothing is written to the row on this path.
    missing = missing_from_chart(db, staging.client_id, staging.entity_id, [proposal.account_code])
    if missing:
        raise ProposalRefused(
            "the proposed account is not in this client's chart, so the proposal was refused: "
            + ", ".join(missing)
        )

    if proposal.confidence is not None and not (
        Decimal("0") <= proposal.confidence <= Decimal("1")
    ):
        raise ProposalRefused("the classifier's confidence was not a number between 0 and 1")

    evidence = dict(proposal.evidence)
    evidence.setdefault("provider", provider.name)
    if proposal.reason:
        evidence.setdefault("reason", proposal.reason)

    staging.proposed_account_code = proposal.account_code
    staging.proposed_account_source = provider.name
    staging.proposed_account_confidence = proposal.confidence
    staging.proposed_account_evidence = evidence
    db.flush()

    audit.record(
        db,
        event_type="transaction_draft.account_proposed",
        entity_type="transaction_staging",
        entity_id=staging.id,
        tenant_id=staging.client_id,
        actor_user_id=actor_user_id,
        summary=f"account proposed by {provider.name}",
        payload={
            "account_code": proposal.account_code,
            "source": provider.name,
            "confidence": str(proposal.confidence) if proposal.confidence is not None else None,
            # A stub is recorded as a stub, so the row can never be read later as
            # the output of a model that never ran.
            "stub": bool(evidence.get("stub")),
        },
    )
    return ClassificationOutcome(
        recorded=True,
        account_code=proposal.account_code,
        source=provider.name,
        confidence=proposal.confidence,
    )


def _route_to_exception_queue(
    db: Session, staging: TransactionStaging, actor_user_id: uuid.UUID | None
) -> ClassificationOutcome:
    """A split leaves this path. It gets a queue record and no proposal."""
    record = db.execute(
        select(ExceptionRecord)
        .where(
            ExceptionRecord.client_id == staging.client_id,
            ExceptionRecord.category == "split_required",
            ExceptionRecord.status == "open",
        )
        .limit(1)
    ).scalars().first()
    if record is None:
        record = ExceptionRecord(
            client_id=staging.client_id,
            category="split_required",
            severity="medium",
            description=(
                "this transaction needs a distribution across several accounts; "
                "a single proposed account would be wrong"
            ),
            financial_impact=staging.amount,
            currency=staging.currency,
            status="open",
        )
        db.add(record)
        db.flush()
        audit.record(
            db,
            event_type="transaction_draft.split_routed",
            entity_type="transaction_staging",
            entity_id=staging.id,
            tenant_id=staging.client_id,
            actor_user_id=actor_user_id,
            summary="transaction routed to the human exception queue for a split",
            payload={"exception_id": str(record.id)},
        )
    staging.requires_distribution = True
    db.flush()
    return ClassificationOutcome(
        recorded=False,
        requires_distribution=True,
        exception_id=record.id,
        refusal="this transaction needs a distribution across several accounts, so it was "
        "routed to the human exception queue instead of being given one account",
    )
