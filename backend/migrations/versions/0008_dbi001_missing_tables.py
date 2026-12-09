"""DBI-001 tables the code did not have.

21 tables from DBI-001 Parts 6-15, created as the document states them: column
names, types, nullability, UUIDv7 primary keys and the foreign keys it marks.
ops.exception_events and monitoring.system_health_events are not created: their
definitions did not arrive as column lists, so they stay open rather than guessed.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = postgresql.JSONB

revision = "0008_dbi001_missing_tables"
down_revision = "0007_dbi001_ops_columns"
branch_labels = None
depends_on = None

SCHEMAS = ("audit", "core", "docs", "finance", "integrations", "knowledge", "monitoring", "ops", "security")

TENANT_PREDICATE = (
    "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on' "
    "OR client_id = nullif(current_setting('app.tenant_id', true), '')::uuid"
)

TENANT_TABLES = [
    "audit.tool_execution_logs",
    "docs.document_extractions",
    "docs.document_versions",
    "docs.documents",
    "finance.closing_periods",
    "finance.journal_draft_lines",
    "finance.journal_drafts",
    "finance.reconciliation_items",
    "finance.reconciliation_runs",
    "finance.reporting_runs",
    "finance.transaction_staging",
    "integrations.external_object_mappings",
    "integrations.integration_connections",
    "knowledge.knowledge_documents",
    "monitoring.cost_records",
    "monitoring.usage_records",
    "ops.exceptions",
]


def upgrade() -> None:
    for schema in SCHEMAS:
        op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")

    op.create_table(
        "agent_evaluations",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("agent_role_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("agent_version_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("evaluation_suite", sa.String(100), nullable=True),
        sa.Column("total_cases", sa.Integer, nullable=True),
        sa.Column("passed_cases", sa.Integer, nullable=True),
        sa.Column("accuracy_score", sa.Numeric(7, 4), nullable=True),
        sa.Column("compliance_score", sa.Numeric(7, 4), nullable=True),
        sa.Column("evaluation_result", sa.String(30), nullable=True),
        sa.Column("evidence", JSONB, nullable=True),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=True),
        schema="core",
    )

    op.create_table(
        "agent_tool_grants",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("agent_role_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("tool_code", sa.String(150), nullable=True),
        sa.Column("permission_mode", sa.String(30), nullable=True),
        sa.Column("client_scope", sa.String(30), nullable=True),
        sa.Column("requires_approval", sa.Boolean, nullable=True),
        sa.Column("max_execution_cost", sa.Numeric(18, 6), nullable=True),
        sa.Column("status", sa.String(20), nullable=True),
        schema="security",
    )


    op.create_table(
        "documents",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("entity_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("document_code", sa.String(100), nullable=True),
        sa.Column("document_type", sa.String(100), nullable=True),
        sa.Column("file_name", sa.String(255), nullable=True),
        sa.Column("mime_type", sa.String(100), nullable=True),
        sa.Column("file_size", sa.BigInteger, nullable=True),
        sa.Column("storage_key", sa.Text, nullable=True),
        sa.Column("checksum_sha256", sa.String(64), nullable=True),
        sa.Column("classification", sa.String(50), nullable=True),
        sa.Column("processing_status", sa.String(30), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
        schema="docs",
    )

    op.create_table(
        "document_versions",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("document_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("version_number", sa.Integer, nullable=True),
        sa.Column("storage_key", sa.Text, nullable=True),
        sa.Column("checksum_sha256", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.UUID(as_uuid=True), nullable=True),
        schema="docs",
    )

    op.create_table(
        "document_extractions",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("document_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("agent_run_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("extraction_model", sa.String(100), nullable=True),
        sa.Column("extracted_fields", JSONB, nullable=True),
        sa.Column("confidence_summary", JSONB, nullable=True),
        sa.Column("validation_status", sa.String(30), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        schema="docs",
    )

    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("scope_type", sa.String(20), nullable=True),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("knowledge_code", sa.String(100), nullable=True),
        sa.Column("title", sa.String(250), nullable=True),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("owner_agent_role_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(30), nullable=True),
        sa.Column("current_version", sa.Integer, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        schema="knowledge",
    )

    op.create_table(
        "knowledge_versions",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("knowledge_document_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("version_number", sa.Integer, nullable=True),
        sa.Column("content", sa.Text, nullable=True),
        sa.Column("content_checksum", sa.String(64), nullable=True),
        sa.Column("approval_status", sa.String(30), nullable=True),
        sa.Column("effective_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_by", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        schema="knowledge",
    )

    op.create_table(
        "transaction_staging",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("entity_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("engagement_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("task_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("document_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("transaction_type", sa.String(50), nullable=True),
        sa.Column("transaction_date", sa.Date, nullable=True),
        sa.Column("accounting_period", sa.Date, nullable=True),
        sa.Column("reference_number", sa.String(150), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("amount", sa.Numeric(20, 4), nullable=True),
        sa.Column("currency", sa.CHAR(3), nullable=True),
        sa.Column("proposed_account_code", sa.String(100), nullable=True),
        sa.Column("transaction_status", sa.String(30), nullable=True),
        sa.Column("external_system_id", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        schema="finance",
    )

    op.create_table(
        "journal_drafts",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("entity_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("engagement_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("task_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("journal_reference", sa.String(100), nullable=True),
        sa.Column("journal_date", sa.Date, nullable=True),
        sa.Column("accounting_period", sa.Date, nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("currency", sa.CHAR(3), nullable=True),
        sa.Column("total_debits", sa.Numeric(20, 4), nullable=True),
        sa.Column("total_credits", sa.Numeric(20, 4), nullable=True),
        sa.Column("journal_status", sa.String(30), nullable=True),
        sa.Column("approval_request_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("external_posting_id", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        schema="finance",
    )

    op.create_table(
        "journal_draft_lines",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("journal_draft_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("line_number", sa.Integer, nullable=True),
        sa.Column("account_code", sa.String(100), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("debit_amount", sa.Numeric(20, 4), nullable=True),
        sa.Column("credit_amount", sa.Numeric(20, 4), nullable=True),
        sa.Column("currency", sa.CHAR(3), nullable=True),
        sa.Column("cost_center", sa.String(100), nullable=True),
        sa.Column("project_code", sa.String(100), nullable=True),
        sa.Column("source_reference", sa.UUID(as_uuid=True), nullable=True),
        schema="finance",
    )

    op.create_table(
        "reconciliation_runs",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("entity_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("task_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("reconciliation_type", sa.String(50), nullable=True),
        sa.Column("account_reference", sa.String(150), nullable=True),
        sa.Column("period_start", sa.Date, nullable=True),
        sa.Column("period_end", sa.Date, nullable=True),
        sa.Column("source_balance", sa.Numeric(20, 4), nullable=True),
        sa.Column("book_balance", sa.Numeric(20, 4), nullable=True),
        sa.Column("difference", sa.Numeric(20, 4), nullable=True),
        sa.Column("currency", sa.CHAR(3), nullable=True),
        sa.Column("status", sa.String(30), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        schema="finance",
    )

    op.create_table(
        "reconciliation_items",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("reconciliation_run_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("source_transaction_reference", sa.String(200), nullable=True),
        sa.Column("ledger_transaction_reference", sa.String(200), nullable=True),
        sa.Column("amount", sa.Numeric(20, 4), nullable=True),
        sa.Column("match_status", sa.String(30), nullable=True),
        sa.Column("match_reason", sa.Text, nullable=True),
        sa.Column("evidence_reference", sa.UUID(as_uuid=True), nullable=True),
        schema="finance",
    )

    op.create_table(
        "closing_periods",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("entity_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("accounting_period", sa.Date, nullable=True),
        sa.Column("closing_type", sa.String(20), nullable=True),
        sa.Column("checklist_status", sa.String(30), nullable=True),
        sa.Column("unresolved_exceptions", sa.Integer, nullable=True),
        sa.Column("qa_status", sa.String(30), nullable=True),
        sa.Column("approval_status", sa.String(30), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        schema="finance",
    )

    op.create_table(
        "reporting_runs",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("entity_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("reporting_period", sa.Date, nullable=True),
        sa.Column("report_type", sa.String(100), nullable=True),
        sa.Column("reporting_currency", sa.CHAR(3), nullable=True),
        sa.Column("source_closing_period_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("calculation_data", JSONB, nullable=True),
        sa.Column("validation_status", sa.String(30), nullable=True),
        sa.Column("release_status", sa.String(30), nullable=True),
        sa.Column("document_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("released_at", sa.DateTime(timezone=True), nullable=True),
        schema="finance",
    )

    op.create_table(
        "exceptions",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("scope_type", sa.String(20), nullable=True),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("task_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("exception_code", sa.String(100), nullable=True),
        sa.Column("category", sa.String(50), nullable=True),
        sa.Column("severity", sa.String(10), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("financial_impact", sa.Numeric(20, 4), nullable=True),
        sa.Column("currency", sa.CHAR(3), nullable=True),
        sa.Column("assigned_agent_role_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(30), nullable=True),
        sa.Column("resolution", sa.Text, nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        schema="ops",
    )

    op.create_table(
        "integration_connections",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("provider_code", sa.String(100), nullable=True),
        sa.Column("integration_type", sa.String(100), nullable=True),
        sa.Column("external_company_id", sa.String(200), nullable=True),
        sa.Column("secret_reference", sa.String(255), nullable=True),
        sa.Column("permission_scope", JSONB, nullable=True),
        sa.Column("connection_status", sa.String(30), nullable=True),
        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        schema="integrations",
    )

    op.create_table(
        "external_object_mappings",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("provider_code", sa.String(100), nullable=True),
        sa.Column("object_type", sa.String(100), nullable=True),
        sa.Column("local_record_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("external_record_id", sa.String(200), nullable=True),
        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sync_status", sa.String(30), nullable=True),
        schema="integrations",
    )

    op.create_table(
        "tool_execution_logs",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("agent_run_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("tool_code", sa.String(150), nullable=True),
        sa.Column("request_hash", sa.String(128), nullable=True),
        sa.Column("execution_status", sa.String(30), nullable=True),
        sa.Column("authorization_result", sa.String(30), nullable=True),
        sa.Column("approval_request_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("duration_ms", sa.BigInteger, nullable=True),
        sa.Column("error_code", sa.String(100), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        schema="audit",
    )

    op.create_table(
        "usage_records",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_instance_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("agent_run_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("model_name", sa.String(100), nullable=True),
        sa.Column("input_tokens", sa.BigInteger, nullable=True),
        sa.Column("output_tokens", sa.BigInteger, nullable=True),
        sa.Column("cached_tokens", sa.BigInteger, nullable=True),
        sa.Column("tool_calls", sa.Integer, nullable=True),
        sa.Column("execution_time_ms", sa.BigInteger, nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=True),
        schema="monitoring",
    )

    op.create_table(
        "cost_records",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_instance_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("workflow_run_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("cost_category", sa.String(100), nullable=True),
        sa.Column("provider", sa.String(100), nullable=True),
        sa.Column("amount", sa.Numeric(20, 8), nullable=True),
        sa.Column("currency", sa.CHAR(3), nullable=True),
        sa.Column("usage_record_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=True),
        schema="monitoring",
    )

    op.create_foreign_key("fk_agent_evaluations_agent_role_id", "agent_evaluations", "agent_roles", ["agent_role_id"], ["id"], source_schema="core", referent_schema="core", ondelete="SET NULL")
    op.create_foreign_key("fk_agent_evaluations_agent_version_id", "agent_evaluations", "agent_versions", ["agent_version_id"], ["id"], source_schema="core", referent_schema="core", ondelete="SET NULL")
    op.create_foreign_key("fk_agent_tool_grants_agent_role_id", "agent_tool_grants", "agent_roles", ["agent_role_id"], ["id"], source_schema="security", referent_schema="core", ondelete="SET NULL")
    op.create_foreign_key("fk_documents_client_id", "documents", "clients", ["client_id"], ["id"], source_schema="docs", referent_schema="core", ondelete="SET NULL")
    op.create_foreign_key("fk_document_versions_document_id", "document_versions", "documents", ["document_id"], ["id"], source_schema="docs", referent_schema="docs", ondelete="SET NULL")
    op.create_foreign_key("fk_document_extractions_document_id", "document_extractions", "documents", ["document_id"], ["id"], source_schema="docs", referent_schema="docs", ondelete="SET NULL")
    op.create_foreign_key("fk_knowledge_versions_knowledge_document_id", "knowledge_versions", "knowledge_documents", ["knowledge_document_id"], ["id"], source_schema="knowledge", referent_schema="knowledge", ondelete="SET NULL")

    for key in TENANT_TABLES:
        schema, name = key.split(".")
        op.execute(f"ALTER TABLE {schema}.{name} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {schema}.{name} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY tenant_isolation ON {schema}.{name} USING ({TENANT_PREDICATE}) WITH CHECK ({TENANT_PREDICATE})")

    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'acos_app') THEN "
        "EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA audit, core, docs, finance, integrations, knowledge, monitoring, ops, security TO acos_app'; "
        "END IF; END $$;"
    )


def downgrade() -> None:
    op.drop_table("cost_records", schema="monitoring")
    op.drop_table("usage_records", schema="monitoring")
    op.drop_table("tool_execution_logs", schema="audit")
    op.drop_table("external_object_mappings", schema="integrations")
    op.drop_table("integration_connections", schema="integrations")
    op.drop_table("exceptions", schema="ops")
    op.drop_table("reporting_runs", schema="finance")
    op.drop_table("closing_periods", schema="finance")
    op.drop_table("reconciliation_items", schema="finance")
    op.drop_table("reconciliation_runs", schema="finance")
    op.drop_table("journal_draft_lines", schema="finance")
    op.drop_table("journal_drafts", schema="finance")
    op.drop_table("transaction_staging", schema="finance")
    op.drop_table("knowledge_versions", schema="knowledge")
    op.drop_table("knowledge_documents", schema="knowledge")
    op.drop_table("document_extractions", schema="docs")
    op.drop_table("document_versions", schema="docs")
    op.drop_table("documents", schema="docs")
    op.drop_table("idempotency_records", schema="ops")
    op.drop_table("agent_tool_grants", schema="security")
    op.drop_table("agent_evaluations", schema="core")
