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
group is kept and every row that names the others is moved onto it, so creating
the index cannot fail on data that the defect already produced, and no
attribution history is lost. A corporate instance (``client_id`` NULL) is its
own group, exactly as the index treats it.

Amended in place on 2026-12-10, before this revision reached any environment
that outlives a test run (``docs/operations/runbook.md``: Development is the only
environment that exists, and it is rebuilt from the seed). The first version
moved four tables and missed three that also name an instance. ``ops.tasks`` was
the damaging one: its foreign key is ``ON DELETE SET NULL``, so a task assigned
to a duplicate came back unassigned after the merge instead of following its
instance to the row that was kept. A follow-up revision could not repair that,
because the loss happens during this migration's ``DELETE``: by the time a later
revision runs, the duplicate id is gone and nothing records what it was. The
merge below is therefore complete, and the repair path for a database that
already applied the earlier version is written down in the runbook section
"The agent instance merge (0038)" rather than guessed at in SQL.

Revision ID: 0038_agent_instance_tenant
Revises: 0037_rls_coverage
"""
from __future__ import annotations

from alembic import op

revision = "0038_agent_instance_tenant"
down_revision = "0037_rls_coverage"
branch_labels = None
depends_on = None

# Every table and column that names an instance, and would lose its attribution
# if a duplicate row were deleted instead of merged. Three of them carry a
# foreign key that nulls the column on delete (ops.agent_runs,
# core.agent_sessions, ops.tasks); the rest would be left pointing at a row that
# no longer exists.
REFERENCE_COLUMNS = (
    ("ops", "agent_runs", "agent_instance_id"),
    ("ops", "tasks", "assigned_agent_instance_id"),
    ("ops", "workflow_steps", "assigned_agent_instance_id"),
    ("core", "agent_sessions", "agent_instance_id"),
    ("core", "agent_session_metadata", "agent_instance_id"),
    ("monitoring", "usage_records", "agent_instance_id"),
    ("monitoring", "cost_records", "agent_instance_id"),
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
    for schema, table, column in REFERENCE_COLUMNS:
        op.execute(
            f"""
            UPDATE {schema}.{table} AS target
            SET {column} = merge.keeper_id
            FROM instance_merge AS merge
            WHERE target.{column} = merge.duplicate_id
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
