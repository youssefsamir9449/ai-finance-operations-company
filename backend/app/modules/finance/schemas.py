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
