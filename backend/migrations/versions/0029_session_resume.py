"""A run can belong to a session, and a session states how much of it is read back.

TIS-001 Part 11.5 lets a session hold multi-turn context. Until now a run and a
session were unrelated rows, so a session recorded a conversation the runtime
never continued. This adds the link and the bound:

* ops.agent_runs.session_id: which conversation the run belongs to, nullable
  because most runs belong to none.
* core.agent_sessions.context_turn_limit: how many of the session's most recent
  turns are read back into a run, default 20, never negative.

The bound is a column rather than a constant so the cap is visible on the session
itself and a reader can see what the runtime was allowed to read, instead of
trusting a number buried in code. A turn is never deleted: the cap limits what a
run reads, not what the record keeps.

Not in DBI-001; recorded in docs/dbi-001-additions.md.

Revision ID: 0029_session_resume
Revises: 0028_agent_sessions
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0029_session_resume"
down_revision = "0028_agent_sessions"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"


def upgrade() -> None:
    op.add_column(
        "agent_sessions",
        sa.Column(
            "context_turn_limit",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("20"),
        ),
        schema="core",
    )
    op.create_check_constraint(
        "ck_agent_session_context_turn_limit",
        "agent_sessions",
        "context_turn_limit >= 0",
        schema="core",
    )
    op.add_column(
        "agent_runs",
        sa.Column(
            "session_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.agent_sessions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        schema="ops",
    )
    op.create_index("ix_agent_runs_session_id", "agent_runs", ["session_id"], schema="ops")
    # The runtime role already holds the four grants on both tables; the new
    # column and index need nothing further.


def downgrade() -> None:
    op.drop_index("ix_agent_runs_session_id", table_name="agent_runs", schema="ops")
    op.drop_column("agent_runs", "session_id", schema="ops")
    op.drop_constraint(
        "ck_agent_session_context_turn_limit", "agent_sessions", type_="check", schema="core"
    )
    op.drop_column("agent_sessions", "context_turn_limit", schema="core")
