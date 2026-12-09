"""Agent session retention: 30 days of content, 12 months of metadata

Founder decision 2026-12-09, Part 11.6. The policy has two halves and they are
deliberately in different places:

* Session content (turns, tool arguments and results, summaries, snapshots) is
  deleted thirty days after the session opened. It is not moved to cold storage
  and it is not kept anywhere else.
* Metadata is kept for twelve months, and the metadata table has no column that
  could hold transcript text, document text or a secret. What it holds is the
  session id, the agent and its version, the model, the client and task
  references, the timestamps, the execution status, token usage and cost, and the
  tool names with a short outcome and an error code.

The tool names have to survive the content they came from, so a turn can carry
them: ``tool_name``, ``outcome_summary`` and ``error_code`` are short, sanitized
fields beside the content, and the purge copies those into metadata before the
content is deleted.

Nothing here encrypts anything. Crypto-erasure for the backup path is a separate
decision with its own migration; this one only guarantees that the live database
stops holding the content.

Revision ID: 0032_session_retention
Revises: 0031_mapping_rules_v2
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0032_session_retention"
down_revision = "0031_mapping_rules_v2"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"

TENANT_PREDICATE = (
    "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on' "
    "OR client_id = nullif(current_setting('app.tenant_id', true), '')::uuid"
)


def upgrade() -> None:
    # When the content went, and when the metadata goes.
    op.add_column("agent_sessions", sa.Column("content_purged_at", sa.DateTime(timezone=True)), schema="core")
    op.add_column("agent_sessions", sa.Column("metadata_expires_at", sa.DateTime(timezone=True)), schema="core")

    # The only trace of a tool call that outlives its content: what was called,
    # how it ended, and which error code. Never its arguments or its result.
    op.add_column("agent_session_turns", sa.Column("tool_name", sa.String(100)), schema="core")
    op.add_column("agent_session_turns", sa.Column("outcome_summary", sa.String(200)), schema="core")
    op.add_column("agent_session_turns", sa.Column("error_code", sa.String(50)), schema="core")

    op.create_table(
        "agent_session_metadata",
        sa.Column(
            "session_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.agent_sessions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("client_id", sa.UUID(as_uuid=True), index=True),
        sa.Column("agent_role_id", sa.UUID(as_uuid=True)),
        sa.Column("agent_version_id", sa.UUID(as_uuid=True)),
        sa.Column("agent_instance_id", sa.UUID(as_uuid=True)),
        sa.Column("model", sa.String(100)),
        sa.Column("task_id", sa.UUID(as_uuid=True)),
        sa.Column("workflow_run_id", sa.UUID(as_uuid=True)),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("execution_status", sa.String(30)),
        sa.Column("prompt_tokens", sa.Integer),
        sa.Column("completion_tokens", sa.Integer),
        sa.Column("total_tokens", sa.Integer),
        sa.Column("cost_amount", sa.Numeric(14, 6)),
        sa.Column("cost_currency", sa.CHAR(3)),
        # [{"tool": "...", "outcome": "...", "error_code": "..."}] and nothing else.
        sa.Column("tool_calls", sa.dialects.postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("content_purged_at", sa.DateTime(timezone=True)),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "cost_amount IS NULL OR cost_amount >= 0", name="ck_session_metadata_cost"
        ),
        sa.CheckConstraint(
            "total_tokens IS NULL OR total_tokens >= 0", name="ck_session_metadata_tokens"
        ),
        schema="core",
    )
    op.execute("ALTER TABLE core.agent_session_metadata ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE core.agent_session_metadata FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON core.agent_session_metadata "
        f"USING ({TENANT_PREDICATE}) WITH CHECK ({TENANT_PREDICATE})"
    )
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON core.agent_session_metadata TO {RUNTIME_ROLE}")


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON core.agent_session_metadata")
    op.drop_table("agent_session_metadata", schema="core")
    for table, column in (
        ("agent_session_turns", "tool_name"),
        ("agent_session_turns", "outcome_summary"),
        ("agent_session_turns", "error_code"),
        ("agent_sessions", "content_purged_at"),
        ("agent_sessions", "metadata_expires_at"),
    ):
        op.drop_column(table, column, schema="core")
