"""DBI-001 schemas: every table the document names moves to its schema.

DBI-001 Part 2.3 splits the database into core, identity, security, ops, docs,
knowledge, finance, integrations, audit and monitoring (plus app), and Part 2.4
creates them in that order. This migration creates all eleven and moves the
tables the document defines; the ones it has not defined yet stay in public.
"""
from __future__ import annotations

from alembic import op

revision = "0003b_dbi001_schemas"
down_revision = "0003_tis001_conformance"
branch_labels = None
depends_on = None

SCHEMAS = (
    "core",
    "identity",
    "security",
    "ops",
    "docs",
    "knowledge",
    "finance",
    "integrations",
    "audit",
    "monitoring",
    "app",
)

MOVES = (
    ("organizations", "core", "organizations"),
    ("departments", "core", "departments"),
    ("clients", "core", "clients"),
    ("client_entities", "core", "client_entities"),
    ("contracts", "core", "contracts"),
    ("service_packages", "core", "service_packages"),
    ("engagements", "core", "engagements"),
    ("service_scopes", "core", "service_scopes"),
    ("client_accounting_configurations", "core", "client_accounting_configurations"),
    ("agent_roles", "core", "agent_roles"),
    ("agent_versions", "core", "agent_versions"),
    ("agent_instances", "core", "agent_instances"),
    ("users", "identity", "users"),
    ("client_users", "identity", "client_memberships"),
    ("permissions", "security", "permission_catalog"),
    ("approval_policies", "security", "approval_policies"),
    ("approval_requests", "ops", "approval_requests"),
    ("approval_decisions", "ops", "approval_decisions"),
    ("audit_events", "audit", "audit_events"),
)


def upgrade() -> None:
    for schema in SCHEMAS:
        op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")

    for old, schema, new in MOVES:
        op.execute(f"ALTER TABLE public.{old} SET SCHEMA {schema}")
        if old != new:
            op.execute(f"ALTER TABLE {schema}.{old} RENAME TO {new}")

    grants = "\n".join(
        f"EXECUTE 'GRANT USAGE ON SCHEMA {schema} TO acos_app';" for schema in SCHEMAS
    )
    op.execute(
        f"""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'acos_app') THEN
                {grants}
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    for old, schema, new in reversed(MOVES):
        if old != new:
            op.execute(f"ALTER TABLE {schema}.{new} RENAME TO {old}")
        op.execute(f"ALTER TABLE {schema}.{old} SET SCHEMA public")
    for schema in reversed(SCHEMAS):
        op.execute(f"DROP SCHEMA IF EXISTS {schema}")
