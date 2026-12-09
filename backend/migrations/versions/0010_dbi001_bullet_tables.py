"""The two DBI-001 tables written as field lists rather than column tables.

Part 13.4 ops.exception_events and Part 15.5 monitoring.system_health_events.
Part 15.5 also has DDL in Part 16, which fixes the types used here. Part 13.4
states the rule that exception records are never deleted just because the issue
was resolved, so the table is append-only: the runtime role may insert and read,
and a trigger rejects UPDATE and DELETE.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

JSONB = postgresql.JSONB

revision = "0010_dbi001_bullet_tables"
down_revision = "0009_dbi001_missing_columns"
branch_labels = None
depends_on = None

APPEND_ONLY = """
CREATE OR REPLACE FUNCTION ops.exception_events_append_only() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'ops.exception_events is append-only: % is not allowed', TG_OP;
END;
$$;

CREATE TRIGGER exception_events_append_only
BEFORE UPDATE OR DELETE ON ops.exception_events
FOR EACH ROW EXECUTE FUNCTION ops.exception_events_append_only();
"""


def upgrade() -> None:
    op.create_table(
        "exception_events",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("exception_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_id", sa.UUID(as_uuid=True)),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("previous_status", sa.String(30)),
        sa.Column("new_status", sa.String(30)),
        sa.Column("event_data", JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        schema="ops",
    )
    op.create_foreign_key(
        "fk_exception_events_exception_id",
        "exception_events",
        "exceptions",
        ["exception_id"],
        ["id"],
        source_schema="ops",
        referent_schema="ops",
        ondelete="CASCADE",
    )
    op.create_index("ix_exception_events_exception_id", "exception_events", ["exception_id"], schema="ops")
    op.execute(APPEND_ONLY)

    op.create_table(
        "system_health_events",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("component", sa.String(150), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("error_code", sa.String(100)),
        sa.Column("event_details", JSONB, nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        schema="monitoring",
    )

    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'acos_app') THEN
                EXECUTE 'GRANT SELECT, INSERT ON ops.exception_events TO acos_app';
                EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON monitoring.system_health_events TO acos_app';
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    op.drop_table("system_health_events", schema="monitoring")
    op.execute("DROP TRIGGER IF EXISTS exception_events_append_only ON ops.exception_events")
    op.execute("DROP FUNCTION IF EXISTS ops.exception_events_append_only()")
    op.drop_table("exception_events", schema="ops")
