"""transaction_status becomes a real state machine (Founder decision, 2026-12-09)

Values: staged, mapping_required, ready_for_promotion, promoted, rejected,
cancelled. Default ``staged``, NOT NULL, with a CHECK constraint, and ``posted``
is deliberately absent: posting is a state of the journal entry, not of the
prepared transaction.

Backfill is conservative: a row linked to a journal entry that exists
(``journal_draft_id`` set) is ``promoted``; every other row, including rows that
were NULL, becomes ``staged``.

Revision ID: 0025_transaction_status
Revises: 0024_account_code_mappings
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0025_transaction_status"
down_revision = "0024_account_code_mappings"
branch_labels = None
depends_on = None

VALUES = ("staged", "mapping_required", "ready_for_promotion", "promoted", "rejected", "cancelled")


def upgrade() -> None:
    op.execute(
        "UPDATE finance.transaction_staging SET transaction_status = 'promoted' "
        "WHERE journal_draft_id IS NOT NULL"
    )
    op.execute(
        "UPDATE finance.transaction_staging SET transaction_status = 'staged' "
        "WHERE transaction_status IS NULL OR transaction_status NOT IN "
        "('staged', 'mapping_required', 'ready_for_promotion', 'promoted', 'rejected', 'cancelled')"
    )
    op.alter_column(
        "transaction_staging",
        "transaction_status",
        existing_type=sa.String(30),
        nullable=False,
        server_default=sa.text("'staged'"),
        schema="finance",
    )
    op.create_check_constraint(
        "ck_transaction_staging_status",
        "transaction_staging",
        "transaction_status IN " + str(VALUES),
        schema="finance",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_transaction_staging_status", "transaction_staging", type_="check", schema="finance"
    )
    op.alter_column(
        "transaction_staging",
        "transaction_status",
        existing_type=sa.String(30),
        nullable=True,
        server_default=None,
        schema="finance",
    )
