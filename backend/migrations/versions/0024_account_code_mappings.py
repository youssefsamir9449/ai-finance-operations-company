"""Account-code mappings, and the promotion link from a prepared transaction

TIS-001 Part 21 F: a prepared transaction has to become a balanced journal
entry. Which account a transaction lands on is client data, not code, and no
reference document states a chart of accounts for any client, so this migration
creates the table that holds the mapping and seeds nothing.

``finance.transaction_staging.journal_draft_id`` is the durable link from a
prepared transaction to the entry it became, so a second promotion is refused
rather than creating a duplicate entry.

Neither the table nor the column exists in DBI-001; both are code-only additions
recorded in ``docs/dbi-001-additions.md``.

Revision ID: 0024_account_code_mappings
Revises: 0023_budgets_guards
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0024_account_code_mappings"
down_revision = "0023_budgets_guards"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"

TENANT_PREDICATE = (
    "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on' "
    "OR client_id = nullif(current_setting('app.tenant_id', true), '')::uuid"
)

# One rule per (client, currency, source field, source value, side). A NULL
# client means "every client"; a NULL currency means "every currency". Partial
# indexes are used because a plain UNIQUE treats NULLs as distinct and would
# allow two competing rules at the same specificity.
UNIQUE_RULES = (
    ("uq_account_mapping_global", "client_id IS NULL AND currency IS NULL",
     "source_field, source_value, side"),
    ("uq_account_mapping_client", "client_id IS NOT NULL AND currency IS NULL",
     "client_id, source_field, source_value, side"),
    ("uq_account_mapping_currency", "client_id IS NULL AND currency IS NOT NULL",
     "currency, source_field, source_value, side"),
    ("uq_account_mapping_client_currency", "client_id IS NOT NULL AND currency IS NOT NULL",
     "client_id, currency, source_field, source_value, side"),
)


def upgrade() -> None:
    op.create_table(
        "account_code_mappings",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column(
            "client_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.clients.id", ondelete="SET NULL"),
            nullable=True,
            index=True,
        ),
        sa.Column("currency", sa.CHAR(3), nullable=True),
        sa.Column("source_field", sa.String(50), nullable=False),
        sa.Column("source_value", sa.String(150), nullable=False),
        sa.Column("side", sa.String(10), nullable=False),
        sa.Column("account_code", sa.String(100), nullable=False),
        sa.Column("source_reference", sa.String(200), nullable=True),
        sa.Column("created_by", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("side IN ('debit', 'credit')", name="ck_account_mapping_side"),
        schema="finance",
    )
    for name, predicate, columns in UNIQUE_RULES:
        op.execute(
            f"CREATE UNIQUE INDEX {name} ON finance.account_code_mappings ({columns}) "
            f"WHERE {predicate}"
        )
    op.execute("ALTER TABLE finance.account_code_mappings ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE finance.account_code_mappings FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON finance.account_code_mappings "
        f"USING ({TENANT_PREDICATE}) WITH CHECK ({TENANT_PREDICATE})"
    )
    op.execute(
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON finance.account_code_mappings TO {RUNTIME_ROLE}"
    )

    op.add_column(
        "transaction_staging",
        sa.Column(
            "journal_draft_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("finance.journal_drafts.id", ondelete="SET NULL"),
            nullable=True,
        ),
        schema="finance",
    )


def downgrade() -> None:
    op.drop_column("transaction_staging", "journal_draft_id", schema="finance")
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON finance.account_code_mappings")
    op.drop_table("account_code_mappings", schema="finance")
