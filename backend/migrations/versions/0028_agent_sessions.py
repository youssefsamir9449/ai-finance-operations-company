"""Agent conversation sessions and their turns (TIS-001 Part 11.5).

Part 11.5 says sessions "may be used where multi-turn context is necessary" and
lists what they are *not* the primary storage for: tasks, workflow status, client
accounting policies, approval decisions, financial transactions, audit evidence.
It names no columns, so this migration adds only what a multi-turn record needs:
who the session belongs to, which agent role and version held it, whether it is
open, and an ordered list of turns.

The exclusion list is enforced by what the tables do not have. There is no task
status, no approval outcome, no transaction, no amount and no policy column, so a
session cannot quietly become the place a decision lives. Task and workflow
references are carried as nullable ids only, for tracing (Part 11.6).

Not in DBI-001; recorded in docs/dbi-001-additions.md.

Revision ID: 0028_agent_sessions
Revises: 0027_cost_attribution
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0028_agent_sessions"
down_revision = "0027_cost_attribution"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"

TENANT_PREDICATE = (
    "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on' "
    "OR client_id = nullif(current_setting('app.tenant_id', true), '')::uuid"
)


def upgrade() -> None:
    op.create_table(
        "agent_sessions",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column(
            "client_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.clients.id", ondelete="CASCADE"),
            nullable=True,
            index=True,
        ),
        sa.Column(
            "agent_role_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.agent_roles.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "agent_version_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.agent_versions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "agent_instance_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.agent_instances.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("task_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("workflow_run_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("status", sa.String(20), nullable=False, server_default=sa.text("'open'")),
        sa.Column("turn_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("opened_by", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('open', 'closed')", name="ck_agent_session_status"),
        sa.CheckConstraint("turn_count >= 0", name="ck_agent_session_turn_count"),
        sa.CheckConstraint(
            "(status = 'open' AND closed_at IS NULL) OR (status = 'closed' AND closed_at IS NOT NULL)",
            name="ck_agent_session_closed_at",
        ),
        schema="core",
    )
    op.create_table(
        "agent_session_turns",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column(
            "session_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.agent_sessions.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("speaker", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("sequence >= 1", name="ck_agent_session_turn_sequence"),
        sa.CheckConstraint(
            "speaker IN ('agent', 'user', 'system', 'tool')", name="ck_agent_session_turn_speaker"
        ),
        sa.UniqueConstraint("session_id", "sequence", name="uq_agent_session_turn_sequence"),
        schema="core",
    )

    for table in ("agent_sessions", "agent_session_turns"):
        op.execute(f"ALTER TABLE core.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE core.{table} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON core.agent_sessions "
        f"USING ({TENANT_PREDICATE}) WITH CHECK ({TENANT_PREDICATE})"
    )
    # A turn is reached through its session, so its policy asks the session who
    # owns it rather than duplicating the client id.
    op.execute(
        """
        CREATE POLICY tenant_isolation ON core.agent_session_turns
        USING (
            EXISTS (
                SELECT 1 FROM core.agent_sessions s
                 WHERE s.id = agent_session_turns.session_id
                   AND (
                       coalesce(current_setting('app.corporate_scope', true), 'off') = 'on'
                       OR s.client_id = nullif(current_setting('app.tenant_id', true), '')::uuid
                   )
            )
        )
        WITH CHECK (
            EXISTS (
                SELECT 1 FROM core.agent_sessions s
                 WHERE s.id = agent_session_turns.session_id
                   AND (
                       coalesce(current_setting('app.corporate_scope', true), 'off') = 'on'
                       OR s.client_id = nullif(current_setting('app.tenant_id', true), '')::uuid
                   )
            )
        )
        """
    )
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON core.agent_sessions TO {RUNTIME_ROLE}")
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON core.agent_session_turns TO {RUNTIME_ROLE}")


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON core.agent_session_turns")
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON core.agent_sessions")
    op.drop_table("agent_session_turns", schema="core")
    op.drop_table("agent_sessions", schema="core")
