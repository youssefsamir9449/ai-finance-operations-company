"""Tenant-aware keys for the document and finance children (DBI-001 Part 17.1).

A version, an extraction, a journal line and a reconciliation item must point at
a parent that belongs to the same client. The composite key carries client_id,
so the database itself refuses a child from another client. Part 17.2 also
forbids a journal line that carries a debit and a credit at once.
"""
from __future__ import annotations

from alembic import op

revision = "0019_finance_document_keys"
down_revision = "0018_enum_value_checks"
branch_labels = None
depends_on = None

UNIQUES = (
    ("docs", "documents", "uq_document_client_id_id"),
    ("finance", "journal_drafts", "uq_journal_draft_client_id_id"),
    ("finance", "reconciliation_runs", "uq_reconciliation_client_id_id"),
)

COMPOSITES = (
    ("docs", "document_versions", "fk_document_version_same_client", "document_id",
     "docs", "documents", "uq_document_client_id_id"),
    ("docs", "document_extractions", "fk_document_extraction_same_client", "document_id",
     "docs", "documents", "uq_document_client_id_id"),
    ("finance", "journal_draft_lines", "fk_journal_line_same_client", "journal_draft_id",
     "finance", "journal_drafts", "uq_journal_draft_client_id_id"),
    ("finance", "reconciliation_items", "fk_reconciliation_item_same_client", "reconciliation_run_id",
     "finance", "reconciliation_runs", "uq_reconciliation_client_id_id"),
)

CHECKS = (
    ("finance", "journal_draft_lines", "ck_journal_line_single_sided",
     "debit_amount IS NULL OR credit_amount IS NULL"),
    ("finance", "journal_draft_lines", "ck_journal_line_non_negative",
     "(debit_amount IS NULL OR debit_amount >= 0) AND (credit_amount IS NULL OR credit_amount >= 0)"),
    ("finance", "reconciliation_runs", "ck_reconciliation_period_order",
     "period_start IS NULL OR period_end IS NULL OR period_start <= period_end"),
)


def _has_constraint(schema: str, table: str, name: str) -> bool:
    from sqlalchemy import text

    return bool(
        op.get_bind()
        .execute(
            text(
                """
                SELECT 1
                  FROM pg_constraint c
                  JOIN pg_class t ON t.oid = c.conrelid
                  JOIN pg_namespace n ON n.oid = t.relnamespace
                 WHERE n.nspname = :schema AND t.relname = :table AND c.conname = :name
                """
            ),
            {"schema": schema, "table": table, "name": name},
        )
        .first()
    )


def upgrade() -> None:
    for schema, table, name in UNIQUES:
        if not _has_constraint(schema, table, name):
            op.execute(
                f"ALTER TABLE {schema}.{table} ADD CONSTRAINT {name} UNIQUE (client_id, id)"
            )
    for schema, table, name, child_col, parent_schema, parent_table, parent_unique in COMPOSITES:
        if not _has_constraint(schema, table, name):
            op.execute(
                f"ALTER TABLE {schema}.{table} ADD CONSTRAINT {name} "
                f"FOREIGN KEY (client_id, {child_col}) "
                f"REFERENCES {parent_schema}.{parent_table} (client_id, id) ON DELETE CASCADE"
            )
    for schema, table, name, expression in CHECKS:
        if not _has_constraint(schema, table, name):
            op.execute(
                f"ALTER TABLE {schema}.{table} ADD CONSTRAINT {name} CHECK ({expression})"
            )


def downgrade() -> None:
    for schema, table, name, _expression in CHECKS:
        op.execute(f"ALTER TABLE {schema}.{table} DROP CONSTRAINT IF EXISTS {name}")
    for schema, table, name, *_ in COMPOSITES:
        op.execute(f"ALTER TABLE {schema}.{table} DROP CONSTRAINT IF EXISTS {name}")
    for schema, table, name in UNIQUES:
        op.execute(f"ALTER TABLE {schema}.{table} DROP CONSTRAINT IF EXISTS {name}")
