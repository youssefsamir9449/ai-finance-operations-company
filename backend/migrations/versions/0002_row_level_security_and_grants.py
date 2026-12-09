"""Row level security policies and runtime role grants

ACOS-001 Part 7.3:
  * every tenant-scoped table includes tenant_id
  * RLS policies restrict access by tenant
  * application authorization is enforced independently
  * production application roles must not have table-owner or bypass privileges
  * migrations are separated from runtime credentials

The runtime role (``acos_app``) owns nothing and has no BYPASSRLS. Policies are
FORCEd so that even the owner role must declare a scope before reading or
writing tenant rows.

Revision ID: 0002_rls_grants
Revises: f31d3656004d
"""
from __future__ import annotations

from alembic import op

revision = "0002_rls_grants"
down_revision = "f31d3656004d"
branch_labels = None
depends_on = None

# Tables whose tenant_id is mandatory.
TENANT_TABLES_REQUIRED = [
    "client_entities",
    "client_contacts",
    "engagements",
    "contracts",
    "service_scopes",
    "client_accounting_configurations",
    "client_readiness_checks",
]

# Tables that carry tenant_id but also hold corporate rows (tenant_id IS NULL).
TENANT_TABLES_OPTIONAL = [
    "agent_instances",
    "approval_requests",
    "audit_events",
    "access_logs",
]

RUNTIME_ROLE = "acos_app"

TENANT_PREDICATE = (
    "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on' "
    "OR tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid"
)

CLIENT_PREDICATE = (
    "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on' "
    "OR id = nullif(current_setting('app.tenant_id', true), '')::uuid"
)


def upgrade() -> None:
    for table in TENANT_TABLES_REQUIRED + TENANT_TABLES_OPTIONAL:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {table} "
            f"USING ({TENANT_PREDICATE}) WITH CHECK ({TENANT_PREDICATE})"
        )

    # The client registry is itself tenant scoped: a client row *is* a tenant.
    op.execute("ALTER TABLE clients ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE clients FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON clients "
        f"USING ({CLIENT_PREDICATE}) WITH CHECK ({CLIENT_PREDICATE})"
    )

    # Runtime privileges: data access only, no DDL, no ownership, no bypass.
    op.execute(f"GRANT USAGE ON SCHEMA public TO {RUNTIME_ROLE}")
    op.execute(
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {RUNTIME_ROLE}"
    )
    op.execute(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {RUNTIME_ROLE}")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {RUNTIME_ROLE}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"GRANT USAGE, SELECT ON SEQUENCES TO {RUNTIME_ROLE}"
    )


def downgrade() -> None:
    for table in TENANT_TABLES_REQUIRED + TENANT_TABLES_OPTIONAL + ["clients"]:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
    op.execute(
        f"REVOKE SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public FROM {RUNTIME_ROLE}"
    )
