"""Budgets, data classification and cost attribution

Three changes, all from the Founder's 2026-12-09 decisions:

* ``monitoring.budgets`` holds the spend limits as data instead of settings, so
  a limit can be changed (with approval) without a redeploy: company, the FO-02
  canary, and the three agent categories.
* ``core.clients.data_classification`` marks a client record as synthetic or
  real. While real client data is not allowed, a record that is not marked
  synthetic is refused by the API.
* ``monitoring.cost_records.model_name`` lets cost be attributed per model as
  well as per agent, client and workflow.

Neither DBI-001 nor the Build Pack defines these columns or this table; they are
code-only additions, recorded in ``docs/dbi-001-additions.md``.

Revision ID: 0023_budgets_guards
Revises: 0022_security_controls
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0023_budgets_guards"
down_revision = "0022_security_controls"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"


def upgrade() -> None:
    op.add_column(
        "clients", sa.Column("data_classification", sa.String(32), nullable=True), schema="core"
    )
    op.add_column(
        "cost_records", sa.Column("model_name", sa.String(100), nullable=True), schema="monitoring"
    )
    op.create_table(
        "budgets",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("code", sa.String(64), nullable=False, unique=True),
        sa.Column("scope", sa.String(20), nullable=False),
        sa.Column("scope_key", sa.String(64), nullable=True),
        sa.Column("currency", sa.CHAR(3), nullable=False, server_default=sa.text("'USD'")),
        sa.Column("per_run_limit", sa.Numeric(12, 4), nullable=True),
        sa.Column("daily_limit", sa.Numeric(12, 4), nullable=True),
        sa.Column("monthly_limit", sa.Numeric(12, 4), nullable=True),
        sa.Column("max_retries", sa.Integer, nullable=True),
        sa.Column("max_tool_calls", sa.Integer, nullable=True),
        sa.Column("warn_threshold_pct", sa.Integer, nullable=False, server_default=sa.text("70")),
        sa.Column("throttle_threshold_pct", sa.Integer, nullable=False, server_default=sa.text("85")),
        sa.Column("hard_stop_threshold_pct", sa.Integer, nullable=False, server_default=sa.text("100")),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("source_reference", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        schema="monitoring",
    )
    op.create_index("ix_budgets_scope_key", "budgets", ["scope", "scope_key"], schema="monitoring")
    # Default privileges cover tables created by the owner, but an explicit
    # grant keeps this table usable by the runtime role even if they are lost.
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON monitoring.budgets TO {RUNTIME_ROLE}")
    op.execute(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA monitoring TO {RUNTIME_ROLE}")


def downgrade() -> None:
    op.drop_index("ix_budgets_scope_key", table_name="budgets", schema="monitoring")
    op.drop_table("budgets", schema="monitoring")
    op.drop_column("cost_records", "model_name", schema="monitoring")
    op.drop_column("clients", "data_classification", schema="core")
