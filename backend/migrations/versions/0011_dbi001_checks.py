"""DBI-001 Part 16 constraints and the ops.agent_runs table.

Part 16 carries the initial DDL, which states CHECK constraints the column tables
do not show. They are added here, after the scope_type values are backfilled so
existing rows satisfy the document's rule that a client-scoped record has a
client and an organization-scoped one does not.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = postgresql.JSONB

revision = "0011_dbi001_checks"
down_revision = "0010_dbi001_bullet_tables"
branch_labels = None
depends_on = None

SCOPE_CHECK = (
    "(scope_type = 'client' AND client_id IS NOT NULL) "
    "OR (scope_type = 'organization' AND client_id IS NULL)"
)

BACKFILL = """
UPDATE {table} SET scope_type = CASE WHEN client_id IS NULL THEN 'organization' ELSE 'client' END
WHERE scope_type IS NULL
"""

CHECKS = (
    ("core", "client_entities", "ck_client_entities_fiscal_month", "fiscal_year_end_month BETWEEN 1 AND 12"),
    ("core", "client_entities", "ck_client_entities_fiscal_day", "fiscal_year_end_day BETWEEN 1 AND 31"),
    ("core", "contracts", "ck_contracts_monthly_fee", "monthly_fee >= 0"),
    ("core", "contracts", "ck_contracts_dates", "end_date IS NULL OR end_date >= start_date"),
    ("core", "service_packages", "ck_service_packages_price", "starting_price >= 0"),
    ("core", "service_packages", "ck_service_packages_transactions", "included_transactions >= 0"),
    ("core", "service_packages", "ck_service_packages_accounts", "included_bank_accounts >= 0"),
    ("core", "service_scopes", "ck_service_scopes_transactions", "transaction_limit >= 0"),
    ("core", "service_scopes", "ck_service_scopes_accounts", "bank_account_limit >= 0"),
    ("ops", "tasks", "ck_tasks_scope", SCOPE_CHECK),
    ("ops", "approval_requests", "ck_approval_requests_scope", SCOPE_CHECK),
    ("ops", "exceptions", "ck_exceptions_scope", SCOPE_CHECK),
    ("knowledge", "knowledge_documents", "ck_knowledge_documents_scope", SCOPE_CHECK),
    ("docs", "documents", "ck_documents_file_size", "file_size >= 0"),
    ("finance", "journal_draft_lines", "ck_journal_lines_debit", "debit_amount >= 0"),
    ("finance", "journal_draft_lines", "ck_journal_lines_credit", "credit_amount >= 0"),
    ("finance", "journal_draft_lines", "ck_journal_lines_one_side", "NOT (debit_amount > 0 AND credit_amount > 0)"),
    ("finance", "reconciliation_runs", "ck_reconciliation_runs_period", "period_end >= period_start"),
    ("monitoring", "cost_records", "ck_cost_records_amount", "amount >= 0"),
)

SCOPE_TABLES = (
    ("ops", "tasks"),
    ("ops", "approval_requests"),
    ("ops", "exceptions"),
    ("knowledge", "knowledge_documents"),
)


def upgrade() -> None:
    op.create_table(
        "agent_runs",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("agent_instance_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_version_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("task_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("client_id", sa.UUID(as_uuid=True)),
        sa.Column("model_name", sa.String(100), nullable=False),
        sa.Column("execution_status", sa.String(30), nullable=False),
        sa.Column("trace_reference", sa.String(255)),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("input_summary", JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("output_summary", JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        schema="ops",
    )
    for column, table in (
        ("agent_instance_id", "agent_instances"),
        ("agent_version_id", "agent_versions"),
        ("task_id", "tasks"),
        ("client_id", "clients"),
    ):
        schema = "core" if table in {"agent_instances", "agent_versions", "clients"} else "ops"
        op.create_foreign_key(
            f"fk_agent_runs_{column}",
            "agent_runs",
            table,
            [column],
            ["id"],
            source_schema="ops",
            referent_schema=schema,
            ondelete="SET NULL",
        )

    for schema, table in SCOPE_TABLES:
        op.execute(BACKFILL.format(table=f"{schema}.{table}"))
    for schema, table, name, expression in CHECKS:
        op.execute(f"ALTER TABLE {schema}.{table} ADD CONSTRAINT {name} CHECK ({expression})")


def downgrade() -> None:
    for schema, table, name, _ in reversed(CHECKS):
        op.execute(f"ALTER TABLE {schema}.{table} DROP CONSTRAINT IF EXISTS {name}")
    op.drop_table("agent_runs", schema="ops")
