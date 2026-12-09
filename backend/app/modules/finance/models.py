"""Finance records: staging, journal drafts, reconciliations, closing, reporting.

DBI-001 Part 12. The database holds the rows; the rules that need the sum of the
children (journal totals against the sum of the lines, Part 12.3 and 17.3) are
enforced by the service in this module, and the tenant-aware keys in migration
0019 keep every child inside its own client.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CHAR, Boolean, Date, DateTime, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDPrimaryKeyMixin


class TransactionStaging(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "transaction_staging"
    __table_args__ = {"schema": "finance"}

    client_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    engagement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    task_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    document_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    # Which reading of the document produced this row (migration 0034). NULL when
    # the draft was keyed by hand or predates the column; never invented.
    extraction_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    transaction_type: Mapped[str | None] = mapped_column(String(50))
    transaction_date: Mapped[date | None] = mapped_column(Date)
    accounting_period: Mapped[date | None] = mapped_column(Date)
    reference_number: Mapped[str | None] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    currency: Mapped[str | None] = mapped_column(CHAR(3))
    proposed_account_code: Mapped[str | None] = mapped_column(String(100))
    # Where the proposal came from, how sure it was, and what it rested on
    # (FO-05 Transaction Classification, founder decision 2026-12-09).
    proposed_account_source: Mapped[str | None] = mapped_column(String(100))
    proposed_account_confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    proposed_account_evidence: Mapped[dict | None] = mapped_column(JSONB)
    # The external system's own code, kept beside the proposal as source evidence.
    external_account_code: Mapped[str | None] = mapped_column(String(100))
    external_account_code_source: Mapped[str | None] = mapped_column(String(200))
    # A transaction needing a split is not one debit and one credit, so it leaves
    # this path for the human exception queue.
    requires_distribution: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # staged -> mapping_required -> ready_for_promotion -> promoted, or rejected/cancelled.
    # NOT NULL with a CHECK constraint (migration 0025); "posted" belongs to the entry.
    transaction_status: Mapped[str] = mapped_column(String(30), default="staged")
    external_system_id: Mapped[str | None] = mapped_column(String(200))
    # Set once the prepared transaction has become a journal draft, so a second
    # promotion is refused instead of creating a duplicate entry (migration 0024).
    journal_draft_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class JournalDraft(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "journal_drafts"
    __table_args__ = (UniqueConstraint("client_id", "id", name="uq_journal_draft_client_id_id"), {"schema": "finance"})

    client_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    engagement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    task_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    journal_reference: Mapped[str | None] = mapped_column(String(100))
    journal_date: Mapped[date | None] = mapped_column(Date)
    accounting_period: Mapped[date | None] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(Text)
    currency: Mapped[str | None] = mapped_column(CHAR(3))
    total_debits: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    total_credits: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    journal_status: Mapped[str | None] = mapped_column(String(30))
    approval_request_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    external_posting_id: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class JournalDraftLine(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "journal_draft_lines"
    __table_args__ = {"schema": "finance"}

    client_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    journal_draft_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    line_number: Mapped[int | None] = mapped_column(Integer)
    account_code: Mapped[str | None] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    debit_amount: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    credit_amount: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    currency: Mapped[str | None] = mapped_column(CHAR(3))
    cost_center: Mapped[str | None] = mapped_column(String(100))
    project_code: Mapped[str | None] = mapped_column(String(100))
    source_reference: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))


class ReconciliationRun(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "reconciliation_runs"
    __table_args__ = (UniqueConstraint("client_id", "id", name="uq_reconciliation_client_id_id"), {"schema": "finance"})

    client_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    task_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    reconciliation_type: Mapped[str | None] = mapped_column(String(50))
    account_reference: Mapped[str | None] = mapped_column(String(150))
    period_start: Mapped[date | None] = mapped_column(Date)
    period_end: Mapped[date | None] = mapped_column(Date)
    source_balance: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    book_balance: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    difference: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    currency: Mapped[str | None] = mapped_column(CHAR(3))
    status: Mapped[str | None] = mapped_column(String(30))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ReconciliationItem(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "reconciliation_items"
    __table_args__ = {"schema": "finance"}

    client_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    reconciliation_run_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    source_transaction_reference: Mapped[str | None] = mapped_column(String(200))
    ledger_transaction_reference: Mapped[str | None] = mapped_column(String(200))
    amount: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    match_status: Mapped[str | None] = mapped_column(String(30))
    match_reason: Mapped[str | None] = mapped_column(Text)
    evidence_reference: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))


class ClosingPeriod(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "closing_periods"
    __table_args__ = {"schema": "finance"}

    client_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    accounting_period: Mapped[date | None] = mapped_column(Date)
    closing_type: Mapped[str | None] = mapped_column(String(20))
    checklist_status: Mapped[str | None] = mapped_column(String(30))
    unresolved_exceptions: Mapped[int | None] = mapped_column(Integer)
    qa_status: Mapped[str | None] = mapped_column(String(30))
    approval_status: Mapped[str | None] = mapped_column(String(30))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ReportingRun(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "reporting_runs"
    __table_args__ = {"schema": "finance"}

    client_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    reporting_period: Mapped[date | None] = mapped_column(Date)
    report_type: Mapped[str | None] = mapped_column(String(100))
    reporting_currency: Mapped[str | None] = mapped_column(CHAR(3))
    source_closing_period_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    calculation_data: Mapped[dict | None] = mapped_column(JSONB)
    validation_status: Mapped[str | None] = mapped_column(String(30))
    release_status: Mapped[str | None] = mapped_column(String(30))
    document_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ClientAccount(Base, UUIDPrimaryKeyMixin):
    """One account in a client's chart of accounts (migration 0031).

    A mapping rule names account codes, and the founder's approval rule says a
    rule is not usable until those codes exist in that client's chart. This is
    the chart: ``entity_id`` NULL means the account belongs to every legal entity
    of the client. Nothing is seeded, because no reference document states a
    chart of accounts for any client.
    """

    __tablename__ = "client_accounts"
    __table_args__ = {"schema": "finance"}

    client_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    account_code: Mapped[str] = mapped_column(String(50), nullable=False)
    account_name: Mapped[str | None] = mapped_column(String(200))
    source_reference: Mapped[str | None] = mapped_column(String(200))
    # Required: a chart row nobody recorded is not evidence of anything.
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AccountCodeMapping(Base, UUIDPrimaryKeyMixin):
    """One approved rule: this key becomes this debit and this credit (migration 0031).

    The key is the founder's: client, legal entity, transaction type, proposed
    account code and an optional currency. A NULL ``currency_code`` is a rule for
    every currency, and a currency-specific rule beats it. ``status`` gates use:
    only an approved rule with recorded approval resolves a transaction.
    """

    __tablename__ = "account_code_mappings"
    __table_args__ = {"schema": "finance"}

    client_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    transaction_type: Mapped[str] = mapped_column(String(50), nullable=False)
    proposed_account_code: Mapped[str] = mapped_column(String(50), nullable=False)
    currency_code: Mapped[str | None] = mapped_column(CHAR(3))
    debit_account_code: Mapped[str] = mapped_column(String(50), nullable=False)
    credit_account_code: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    source_reference: Mapped[str | None] = mapped_column(String(200))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Retirement is recorded on the row as well as in the audit log, and is
    # mandatory when the status is retired (migration 0031).
    retired_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    retired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

