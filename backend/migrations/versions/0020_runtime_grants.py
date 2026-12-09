"""Runtime role grants for every table created after 0008, and RLS on agent runs

ACOS-001 Part 7.3: the runtime role (``acos_app``) owns nothing and has no
BYPASSRLS, so every table needs an explicit grant before the API can read or
write it. Migration 0008 granted on the tables that existed then; tables added
afterwards (``ops.agent_runs`` from 0011, the finance and document tables from
0019, and anything else later) inherited nothing, which surfaced as
``permission denied for table agent_runs`` when the budget check joined it.

The grant is repeated across the whole schema set rather than only the new
tables so that a table added without its own grant statement cannot fail at
runtime again. Default privileges are set per schema for the same reason.

``ops.agent_runs`` is client scoped like the rest of the operational tables, so
it also gets the tenant policy used elsewhere: a row is visible when the session
declares the row's client as its tenant, or when the session is in corporate
scope.

Revision ID: 0020_runtime_grants
Revises: 0019_finance_document_keys
"""
from __future__ import annotations

from alembic import op

revision = "0020_runtime_grants"
down_revision = "0019_finance_document_keys"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"

SCHEMAS = (
    "audit",
    "core",
    "docs",
    "finance",
    "identity",
    "integrations",
    "knowledge",
    "monitoring",
    "ops",
    "security",
)

CLIENT_PREDICATE = (
    "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on' "
    "OR client_id = nullif(current_setting('app.tenant_id', true), '')::uuid"
)


def upgrade() -> None:
    for schema in SCHEMAS:
        op.execute(f"GRANT USAGE ON SCHEMA {schema} TO {RUNTIME_ROLE}")
        op.execute(
            f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {schema} "
            f"TO {RUNTIME_ROLE}"
        )
        op.execute(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {schema} TO {RUNTIME_ROLE}")
        op.execute(
            f"ALTER DEFAULT PRIVILEGES IN SCHEMA {schema} "
            f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {RUNTIME_ROLE}"
        )
        op.execute(
            f"ALTER DEFAULT PRIVILEGES IN SCHEMA {schema} "
            f"GRANT USAGE, SELECT ON SEQUENCES TO {RUNTIME_ROLE}"
        )

    op.execute("ALTER TABLE ops.agent_runs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ops.agent_runs FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON ops.agent_runs "
        f"USING ({CLIENT_PREDICATE}) WITH CHECK ({CLIENT_PREDICATE})"
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON ops.agent_runs")
    op.execute("ALTER TABLE ops.agent_runs NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ops.agent_runs DISABLE ROW LEVEL SECURITY")
    for schema in SCHEMAS:
        op.execute(f"REVOKE SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {schema} FROM {RUNTIME_ROLE}")
