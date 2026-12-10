"""An agent instance cannot be duplicated, so no two clients can share one

Founder decision 2026-12-10 (agent instance isolation). The runner selected an
instance by ``agent_role_id`` alone and took the newest one, so the first client
to run a role owned the instance every later client's runs, cost records and
traces were attributed to; two concurrent first runs could also both insert.

The runtime now selects and creates the instance inside the task's tenant. This
migration is the guarantee behind that: DBI-001 16.4 specifies a unique index on
``(agent_role_id, client_id, instance_name)`` with ``NULLS NOT DISTINCT`` for
``core.agent_instances`` and it was never created, so a second instance with the
same role, tenant and name could always be inserted.

Rows that already duplicate a group are merged first: the earliest row of each
group is kept and the runs, sessions, usage records and cost records pointing at
the others are moved onto it, so creating the index cannot fail on data that the
defect already produced, and no attribution history is lost. A corporate
instance (``client_id`` NULL) is its own group, exactly as the index treats it.

Revision ID: 0038_agent_instance_tenant
Revises: 0037_rls_coverage
"""
from __future__ import annotations

from alembic import op

revision = "0038_agent_instance_tenant"
down_revision = "0037_rls_coverage"
branch_labels = None
depends_on = None

# Every table that names an instance and would lose its attribution if a
# duplicate row were deleted instead of merged.
REFERENCES = (
    ("ops", "agent_runs"),
    ("core", "agent_sessions"),
    ("monitoring", "usage_records"),
    ("monitoring", "cost_records"),
)


def upgrade() -> None:
    # Row level security is forced on core.agent_instances, so the owner role
    # reads nothing without a scope; the merge has to see every tenant's rows.
    op.execute("SELECT set_config('app.corporate_scope', 'on', true)")

    # PARTITION BY groups NULL client_id with NULL, the same way the index does.
    op.execute(
        """
        CREATE TEMPORARY TABLE instance_merge AS
        SELECT id AS duplicate_id, keeper_id
        FROM (
            SELECT id,
                   first_value(id) OVER (
                       PARTITION BY agent_role_id, client_id, instance_name
                       ORDER BY created_at, id
                   ) AS keeper_id
            FROM core.agent_instances
        ) ranked
        WHERE id <> keeper_id
        """
    )
    for schema, table in REFERENCES:
        op.execute(
            f"""
            UPDATE {schema}.{table} AS target
            SET agent_instance_id = merge.keeper_id
            FROM instance_merge AS merge
            WHERE target.agent_instance_id = merge.duplicate_id
            """
        )
    op.execute(
        """
        DELETE FROM core.agent_instances AS duplicate
        USING instance_merge AS merge
        WHERE duplicate.id = merge.duplicate_id
        """
    )
    op.execute("DROP TABLE instance_merge")

    op.execute(
        """
        CREATE UNIQUE INDEX uq_agent_instance_name
        ON core.agent_instances (agent_role_id, client_id, instance_name)
        NULLS NOT DISTINCT
        """
    )


def downgrade() -> None:
    # The merge above is not reversed: the duplicate rows it removed carried no
    # data of their own, only references that now point at the row that was kept.
    op.execute("DROP INDEX IF EXISTS core.uq_agent_instance_name")
