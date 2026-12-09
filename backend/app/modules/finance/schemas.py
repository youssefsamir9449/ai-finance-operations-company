from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class JournalLineIn(BaseModel):
    account_code: str = Field(min_length=1, max_length=100)
    description: str | None = None
    debit_amount: Decimal | None = Field(default=None, ge=0)
    credit_amount: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    cost_center: str | None = Field(default=None, max_length=100)
    project_code: str | None = Field(default=None, max_length=100)
    source_reference: uuid.UUID | None = None


class JournalDraftCreate(BaseModel):
    journal_reference: str = Field(min_length=1, max_length=100)
    journal_date: date | None = None
    accounting_period: date | None = None
    description: str | None = None
    currency: str = Field(min_length=3, max_length=3)
    lines: list[JournalLineIn]


class JournalLineOut(BaseModel):
    id: uuid.UUID
    line_number: int | None
    account_code: str | None
    description: str | None
    debit_amount: Decimal | None
    credit_amount: Decimal | None
    currency: str | None
    cost_center: str | None
    project_code: str | None
    source_reference: uuid.UUID | None

    model_config = {"from_attributes": True}


class JournalDraftOut(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID | None
    journal_reference: str | None
    journal_date: date | None
    accounting_period: date | None
    description: str | None
    currency: str | None
    total_debits: Decimal | None
    total_credits: Decimal | None
    journal_status: str | None
    approval_request_id: uuid.UUID | None
    created_at: datetime | None
    lines: list[JournalLineOut] = []

    model_config = {"from_attributes": True}


class ReconciliationCreate(BaseModel):
    reconciliation_type: str = Field(min_length=1, max_length=50)
    account_reference: str | None = Field(default=None, max_length=150)
    period_start: date | None = None
    period_end: date | None = None
    source_balance: Decimal | None = None
    book_balance: Decimal | None = None
    currency: str = Field(min_length=3, max_length=3)


class ReconciliationItemIn(BaseModel):
    source_transaction_reference: str | None = Field(default=None, max_length=200)
    ledger_transaction_reference: str | None = Field(default=None, max_length=200)
    amount: Decimal | None = None
    match_status: str = Field(default="unmatched", max_length=30)
    match_reason: str | None = None
    evidence_reference: uuid.UUID | None = None


class ReconciliationItemOut(BaseModel):
    id: uuid.UUID
    source_transaction_reference: str | None
    ledger_transaction_reference: str | None
    amount: Decimal | None
    match_status: str | None
    match_reason: str | None
    evidence_reference: uuid.UUID | None

    model_config = {"from_attributes": True}


class ReconciliationOut(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID | None
    reconciliation_type: str | None
    account_reference: str | None
    period_start: date | None
    period_end: date | None
    source_balance: Decimal | None
    book_balance: Decimal | None
    difference: Decimal | None
    currency: str | None
    status: str | None
    completed_at: datetime | None
    items: list[ReconciliationItemOut] = []

    model_config = {"from_attributes": True}


class TransactionDraftCreate(BaseModel):
    """A prepared transaction (TIS-001 Part 21 F: "Transaction drafts can be created").

    Every field is optional because DBI-001 Part 12 does not state which of them
    a draft must carry; what a draft must not do is carry a negative amount or a
    document from another client.
    """

    transaction_type: str | None = Field(default=None, max_length=50)
    transaction_date: date | None = None
    accounting_period: date | None = None
    reference_number: str | None = Field(default=None, max_length=150)
    description: str | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    proposed_account_code: str | None = Field(default=None, max_length=100)
    # Provenance of the FO-05 proposal: which classifier proposed it, how sure it
    # was, and the evidence it rested on (founder decision 2026-12-09).
    proposed_account_source: str | None = Field(default=None, max_length=100)
    proposed_account_confidence: Decimal | None = Field(default=None, ge=0, le=1)
    proposed_account_evidence: dict | None = None
    # The external system's own code, kept as evidence rather than replacing the
    # proposal; normalising it is a documented step, not an automatic swap.
    external_account_code: str | None = Field(default=None, max_length=100)
    external_account_code_source: str | None = Field(default=None, max_length=200)
    # A split journal is not a single debit and credit; it leaves this path.
    requires_distribution: bool = False
    document_id: uuid.UUID | None = None
    engagement_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None
    entity_id: uuid.UUID | None = None
    external_system_id: str | None = Field(default=None, max_length=200)


class TransactionExtractionOut(BaseModel):
    """What an extraction produced: the record, the drafts, and who made them."""

    extraction_id: uuid.UUID
    drafts: list[uuid.UUID]
    source: str | None = None


class TransactionDraftOut(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID | None
    entity_id: uuid.UUID | None
    engagement_id: uuid.UUID | None
    task_id: uuid.UUID | None
    document_id: uuid.UUID | None
    # The extraction that produced this draft, when one did.
    extraction_id: uuid.UUID | None = None
    transaction_type: str | None
    transaction_date: date | None
    accounting_period: date | None
    reference_number: str | None
    description: str | None
    amount: Decimal | None
    currency: str | None
    proposed_account_code: str | None
    proposed_account_source: str | None = None
    proposed_account_confidence: Decimal | None = None
    proposed_account_evidence: dict | None = None
    external_account_code: str | None = None
    external_account_code_source: str | None = None
    requires_distribution: bool = False
    transaction_status: str | None
    journal_draft_id: uuid.UUID | None
    external_system_id: str | None
    created_at: datetime | None

    model_config = {"from_attributes": True}


class TransactionEvidenceLink(BaseModel):
    document_id: uuid.UUID


class EvidenceDocumentOut(BaseModel):
    id: uuid.UUID
    file_name: str | None
    document_type: str | None
    processing_status: str | None

    model_config = {"from_attributes": True}


class JournalLineEvidenceOut(BaseModel):
    line_id: uuid.UUID
    line_number: int | None
    account_code: str | None
    document: EvidenceDocumentOut | None


class ClientAccountIn(BaseModel):
    """One account in a client's chart of accounts. Nothing is seeded."""

    client_id: uuid.UUID
    entity_id: uuid.UUID | None = None
    account_code: str = Field(min_length=1, max_length=50)
    account_name: str | None = Field(default=None, max_length=200)
    source_reference: str | None = Field(default=None, max_length=200)


class ClientAccountOut(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID
    entity_id: uuid.UUID | None
    account_code: str
    account_name: str | None
    source_reference: str | None
    created_by: uuid.UUID | None = None
    created_at: datetime | None

    model_config = {"from_attributes": True}


class AccountCodeMappingIn(BaseModel):
    """One rule: this key becomes this debit and this credit.

    The key is the founder's: client, entity, transaction type, proposed account
    code and an optional currency. A rule is recorded as a draft and answers no
    transaction until it is approved.
    """

    client_id: uuid.UUID
    entity_id: uuid.UUID
    transaction_type: str = Field(min_length=1, max_length=50)
    proposed_account_code: str = Field(min_length=1, max_length=50)
    currency_code: str | None = Field(default=None, min_length=3, max_length=3)
    debit_account_code: str = Field(min_length=1, max_length=50)
    credit_account_code: str = Field(min_length=1, max_length=50)
    source_reference: str | None = Field(default=None, max_length=200)


class AccountCodeMappingOut(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID
    entity_id: uuid.UUID
    transaction_type: str
    proposed_account_code: str
    currency_code: str | None
    debit_account_code: str
    credit_account_code: str
    status: str
    source_reference: str | None
    created_by: uuid.UUID | None = None
    created_at: datetime | None
    approved_by: uuid.UUID | None = None
    approved_at: datetime | None
    retired_by: uuid.UUID | None = None
    retired_at: datetime | None

    model_config = {"from_attributes": True}


class PromotionRequest(BaseModel):
    approval_request_id: uuid.UUID


class MappingAppliedOut(BaseModel):
    """The approved rule that was applied, by its composite key.

    Founder decision 2026-12-09: the key is client_id + legal_entity_id +
    transaction_type + proposed_account_code, and the two account codes are
    named on the rule itself. There is no per-side row and no inferred direction.
    """

    client_id: str
    legal_entity_id: str | None
    transaction_type: str
    proposed_account_code: str
    debit_account_code: str
    credit_account_code: str
    rule_id: uuid.UUID | None = None


class PromotionOut(BaseModel):
    transaction_draft_id: uuid.UUID
    journal_draft_id: uuid.UUID
    journal_reference: str | None
    mapping: MappingAppliedOut
    lines: list[JournalLineOut]
