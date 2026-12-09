"""Two tenant-scoped tables were readable across tenants

Every table carrying a ``client_id`` is supposed to have row level security
forced and a policy that limits a session to its own tenant. Two did not:
``ops.task_dependencies`` and ``knowledge.knowledge_versions`` both carry the
column and neither had RLS enabled, so a session scoped to one client could read
another client's rows. Nothing surfaced it because the drift and RLS checks
counted what exists rather than what is missing.

``task_dependencies`` derives its tenant from the task it belongs to instead of
copying ``client_id``: a dependency is never more than its task's tenant, and
deriving it means the two cannot disagree. ``knowledge_versions`` uses the
standard ``client_id`` predicate every other client-scoped table uses.

``tests/test_rls_coverage.py`` walks the schema and fails if another table with a
``client_id`` arrives without a policy, so this cannot happen again quietly.

Revision ID: 0037_rls_coverage
Revises: 0036_catalogue_uniqueness
"""
from __future__ import annotations

from alembic import op

revision = "0037_rls_coverage"
down_revision = "0036_catalogue_uniqueness"
branch_labels = None
depends_on = None

CORPORATE = "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on'"
TENANT = "nullif(current_setting('app.tenant_id', true), '')::uuid"

CLIENT_PREDICATE = f"{CORPORATE} OR client_id = {TENANT}"
DEPENDENCY_PREDICATE = (
    f"{CORPORATE} OR EXISTS (SELECT 1 FROM ops.tasks t "
    f"WHERE t.id = task_id AND t.client_id = {TENANT})"
)


def _apply(table: str, schema: str, predicate: str) -> None:
    op.execute(f"ALTER TABLE {schema}.{table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {schema}.{table} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON {schema}.{table} "
        f"USING ({predicate}) WITH CHECK ({predicate})"
    )


def upgrade() -> None:
    _apply("task_dependencies", "ops", DEPENDENCY_PREDICATE)
    _apply("knowledge_versions", "knowledge", CLIENT_PREDICATE)


def downgrade() -> None:
    for table, schema in (("knowledge_versions", "knowledge"), ("task_dependencies", "ops")):
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {schema}.{table}")
        op.execute(f"ALTER TABLE {schema}.{table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {schema}.{table} DISABLE ROW LEVEL SECURITY")
