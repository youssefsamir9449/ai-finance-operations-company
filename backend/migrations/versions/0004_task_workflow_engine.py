"""Milestone 4: task and workflow engine tables (TIS-001 Part 4.3 D/E, Part 12).

Creates the task and workflow tables, the handoff and outbox records the engine
needs, and adds ``client_users.client_role``.

The tables are created from the ORM metadata for exactly this list, so the
columns cannot drift from the models; the RLS policies, grants and the extra
indexes the document asks for are written out below.

Revision ID: 0004_task_workflow_engine
Revises: 0003_tis001_conformance
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.core.uuidv7 import ensure_uuidv7
from sqlalchemy.dialects import postgresql

from app.core.database import Base
from app.shared import models  # noqa: F401  (registers every table)

revision = "0004_task_workflow_engine"
down_revision = "0003b_dbi001_schemas"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"
SCHEMA = "ops"

# Parents first: create_all also sorts these, the order is here for downgrade.
NEW_TABLES = [
    "workflow_definitions",
    "workflow_versions",
    "workflow_runs",
    "workflow_steps",
    "tasks",
    "task_events",
    "task_dependencies",
    "task_handoffs",
    "outbox_events",
]

TENANT_TABLES = ["workflow_runs", "workflow_steps", "tasks", "task_events", "task_handoffs"]

TENANT_PREDICATE = (
    "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on' "
    "OR tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid"
)


def upgrade() -> None:
    ensure_uuidv7(op.get_bind())
    bind = op.get_bind()
    Base.metadata.create_all(
        bind=bind, tables=[Base.metadata.tables[f"{SCHEMA}.{name}"] for name in NEW_TABLES]
    )

    # TIS-001 Part 4.3 D: a self dependency is rejected by the database, and the
    # composite tenant key makes a cross-client task link impossible (Part 4.5).
    op.create_unique_constraint("uq_workflow_run_client_id_id", "workflow_runs", ["client_id", "id"], schema=SCHEMA)
    op.create_foreign_key(
        "fk_task_workflow_run_same_client",
        "tasks",
        "workflow_runs",
        ["client_id", "workflow_run_id"],
        ["client_id", "id"],
        source_schema=SCHEMA,
        referent_schema=SCHEMA,
        ondelete="SET NULL",
    )

    # Part 4.4 index list: task status, task due date, workflow run id,
    # idempotency key, created_at.
    op.create_index("ix_tasks_status", "tasks", ["status"], schema=SCHEMA)
    op.create_index("ix_tasks_created_at", "tasks", ["created_at"], schema=SCHEMA)
    op.create_index("ix_task_events_created_at", "task_events", ["created_at"], schema=SCHEMA)
    op.create_index("ix_workflow_runs_status", "workflow_runs", ["status"], schema=SCHEMA)
    op.create_index("ix_workflow_steps_status", "workflow_steps", ["status"], schema=SCHEMA)
    op.create_index("ix_outbox_events_status", "outbox_events", ["status", "next_attempt_at"], schema=SCHEMA)

    # TIS-001 Part 5.1: every tenant scoped table is protected by RLS.
    for table in TENANT_TABLES:
        op.execute(f"ALTER TABLE {SCHEMA}.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {SCHEMA}.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {SCHEMA}.{table} "
            f"USING ({TENANT_PREDICATE}) WITH CHECK ({TENANT_PREDICATE})"
        )

    # Milestone 4 decision: a portal identity may carry its own client role.
    op.add_column("client_memberships", sa.Column("client_role", sa.String(64)), schema="identity")

    op.execute(
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON "
        f"{', '.join(f'{SCHEMA}.{name}' for name in NEW_TABLES)} TO {RUNTIME_ROLE}"
    )


def downgrade() -> None:
    op.drop_column("client_memberships", "client_role", schema="identity")
    for table in TENANT_TABLES:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {SCHEMA}.{table}")
        op.execute(f"ALTER TABLE {SCHEMA}.{table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {SCHEMA}.{table} DISABLE ROW LEVEL SECURITY")
    bind = op.get_bind()
    Base.metadata.drop_all(
        bind=bind, tables=[Base.metadata.tables[f"{SCHEMA}.{name}"] for name in reversed(NEW_TABLES)]
    )
