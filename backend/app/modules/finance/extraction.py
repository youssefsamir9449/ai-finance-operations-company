"""Document extraction into transaction drafts, behind a provider seam.

Founder decision 2026-12-09, FO-05 and the extraction path. The extraction turns
a document's fields into prepared transactions, and it is built the same way the
classifier is: the model sits behind :class:`ExtractionProvider`, and everything
around it -- what is written, what is refused, and what provenance is kept -- is
provable without a model and without pretending one ran.

The rules, and each one is a refusal rather than a guess:

* No provider configured: nothing is extracted, and the caller is told.
* A document with no stored content has nothing to extract.
* Every extracted transaction needs an amount and a date. A batch with one
  incomplete row is refused whole, because a partly written batch would leave the
  caller unsure which transactions exist.
* Nothing here proposes an account. The extraction records what the document
  said; FO-05 classifies it, and the classifier's own refusals apply.

Provenance: the extraction row keeps the model that produced it, the fields it
returned and its confidence, and each transaction draft points at the document it
came from. The extraction is queued as pending review, never auto-promoted.
"""
from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.modules.audit import service as audit
from app.modules.documents.models import Document, DocumentExtraction
from app.modules.finance.models import TransactionStaging

STUB_SOURCE = "stub:v0"


class ExtractionRefused(Exception):
    """The extraction cannot be recorded, and nothing is written."""


class NoExtractionProvider(ExtractionRefused):
    """No extraction provider is configured. A refusal, never a fallback."""


@dataclass(frozen=True)
class ExtractedTransaction:
    """One transaction as the document stated it. Nothing is inferred here."""

    amount: Decimal | None
    transaction_date: date | None
    description: str | None = None
    transaction_type: str | None = None
    currency: str | None = None
    reference_number: str | None = None
    external_account_code: str | None = None

    def as_fields(self) -> dict[str, Any]:
        return {
            "amount": str(self.amount) if self.amount is not None else None,
            "transaction_date": self.transaction_date.isoformat()
            if self.transaction_date
            else None,
            "description": self.description,
            "transaction_type": self.transaction_type,
            "currency": self.currency,
            "reference_number": self.reference_number,
            "external_account_code": self.external_account_code,
        }


@dataclass(frozen=True)
class ExtractionRequest:
    """What the extractor is allowed to see: the document's identity, not its bytes."""

    document_id: uuid.UUID
    client_id: uuid.UUID | None
    file_name: str | None
    mime_type: str | None


@dataclass(frozen=True)
class ExtractionResult:
    transactions: list[ExtractedTransaction] = field(default_factory=list)
    confidence: dict[str, Any] = field(default_factory=dict)
    evidence: dict[str, Any] = field(default_factory=dict)


class ExtractionProvider(ABC):
    """Where the extraction comes from. The only thing a model swap changes."""

    #: Recorded as the extraction's model, so a stub can never read as a model.
    name: str = "unset"

    @abstractmethod
    def extract(self, request: ExtractionRequest) -> ExtractionResult:
        """Read the document and return what it states."""


class StubExtractionProvider(ExtractionProvider):
    """A deterministic stand-in, for tests only.

    It reads nothing. The caller hands it the transactions to return, and it
    repeats them with a source and an evidence marker that say a stub produced
    them, so no row written through it can be read later as a model's output.
    """

    name = STUB_SOURCE

    def __init__(self, transactions: list[ExtractedTransaction] | None = None) -> None:
        self._transactions = list(transactions or [])

    def extract(self, request: ExtractionRequest) -> ExtractionResult:
        return ExtractionResult(
            transactions=list(self._transactions),
            confidence={"stub": True},
            evidence={
                "stub": True,
                "note": "produced by the stub transport, not by a model",
                "file_name": request.file_name,
            },
        )


def build_provider(settings=None) -> ExtractionProvider | None:
    """The extractor this deployment is configured for, or None.

    ``none`` is the default and it means no extraction happens. The stub is never
    selectable by configuration; tests construct it.
    """
    if settings is None:
        from app.core.config import settings as configured

        settings = configured
    choice = getattr(settings, "extraction_provider", "none") or "none"
    if choice == "none":
        return None
    raise ValueError(f"unknown extraction provider: {choice}")


@dataclass
class ExtractionOutcome:
    extraction_id: uuid.UUID | None = None
    drafts: list[uuid.UUID] = field(default_factory=list)
    source: str | None = None


def extract_to_drafts(
    db: Session,
    document: Document,
    provider: ExtractionProvider | None,
    *,
    actor_user_id: uuid.UUID | None = None,
    now: datetime | None = None,
) -> ExtractionOutcome:
    """Turn one document into prepared transactions, and record how.

    Everything is validated before anything is written: the provider, the
    document's content, and every row's amount and date. A refusal writes nothing.
    """
    now = now or datetime.now(timezone.utc)
    if document.storage_key is None:
        raise ExtractionRefused(
            "this document has no stored content, so there is nothing to extract"
        )
    if provider is None:
        raise NoExtractionProvider(
            "no extraction provider is configured; nothing was extracted and nothing was written"
        )

    result = provider.extract(
        ExtractionRequest(
            document_id=document.id,
            client_id=document.client_id,
            file_name=document.file_name,
            mime_type=document.mime_type,
        )
    )

    incomplete = [
        index
        for index, item in enumerate(result.transactions)
        if item.amount is None or item.transaction_date is None
    ]
    if incomplete:
        raise ExtractionRefused(
            "an extracted transaction without an amount or a date is not a transaction; "
            f"rows {incomplete} are incomplete, so the whole batch was refused"
        )

    evidence = dict(result.evidence)
    evidence.setdefault("provider", provider.name)

    extraction = DocumentExtraction(
        client_id=document.client_id,
        document_id=document.id,
        extraction_model=provider.name,
        extracted_fields={
            "transactions": [item.as_fields() for item in result.transactions],
            "evidence": evidence,
        },
        confidence_summary=dict(result.confidence),
        validation_status="pending",
        created_at=now,
    )
    db.add(extraction)
    db.flush()

    drafts: list[TransactionStaging] = []
    for item in result.transactions:
        draft = TransactionStaging(
            client_id=document.client_id,
            entity_id=document.entity_id,
            document_id=document.id,
            # The draft names the reading that produced it, not only the document.
            extraction_id=extraction.id,
            transaction_type=item.transaction_type,
            transaction_date=item.transaction_date,
            description=item.description,
            amount=item.amount,
            currency=item.currency,
            reference_number=item.reference_number,
            external_account_code=item.external_account_code,
            external_account_code_source=provider.name
            if item.external_account_code
            else None,
            transaction_status="staged",
            created_at=now,
        )
        db.add(draft)
        drafts.append(draft)
    db.flush()

    audit.record(
        db,
        event_type="document.extraction_materialised",
        entity_type="document",
        entity_id=document.id,
        tenant_id=document.client_id,
        actor_user_id=actor_user_id,
        summary=f"{len(drafts)} transaction drafts prepared by {provider.name}",
        payload={
            "extraction_id": str(extraction.id),
            "drafts": [str(draft.id) for draft in drafts],
            "source": provider.name,
            # A stub is recorded as a stub, in the same way the classifier does it.
            "stub": bool(evidence.get("stub")),
        },
    )
    return ExtractionOutcome(
        extraction_id=extraction.id,
        drafts=[draft.id for draft in drafts],
        source=provider.name,
    )
