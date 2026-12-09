"""Session content leaves the database: the row keeps a reference, not the text

Founder decision 2026-12-09, Part 11.6, option (b). Session content is written to
a separate encrypted store with a per-object key and a lifecycle rule, and the
database keeps only a reference. The thirty-day rule then holds for a backup by
construction: the backup never contained the content.

So a turn now carries exactly one of two things:

* ``content`` -- the text itself, for a deployment with no store configured, and
  for the rows written before a store existed.
* ``content_ref`` -- the store's reference, with ``content`` left null.

A check constraint keeps them exclusive, so a row cannot claim to have content in
two places and a purge cannot miss one of them.

Revision ID: 0033_session_content_store
Revises: 0032_session_retention
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0033_session_content_store"
down_revision = "0032_session_retention"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("agent_session_turns", sa.Column("content_ref", sa.Text()), schema="core")
    # Content becomes optional because a store-backed turn has none in the row.
    op.alter_column(
        "agent_session_turns", "content", existing_type=sa.Text(), nullable=True, schema="core"
    )
    op.create_check_constraint(
        "ck_agent_session_turn_content_or_ref",
        "agent_session_turns",
        "(content IS NULL) <> (content_ref IS NULL)",
        schema="core",
    )


def downgrade() -> None:
    # Restoring NOT NULL would fail on any store-backed row, and silently deleting
    # those rows would be worse. Refuse, and say why.
    bound = op.get_bind()
    # The turns table is under FORCEd row level security, so the count is taken
    # with the scope switched on; otherwise it reads zero and the guard is blind.
    bound.execute(sa.text("SELECT set_config('app.corporate_scope', 'on', true)"))
    orphaned = bound.execute(
        sa.text("SELECT count(*) FROM core.agent_session_turns WHERE content IS NULL")
    ).scalar_one()
    if orphaned:
        raise RuntimeError(
            f"{orphaned} turn rows hold a store reference and no content; "
            "restoring NOT NULL would either fail or lose them. Drain the store "
            "back into content before downgrading."
        )
    op.drop_constraint(
        "ck_agent_session_turn_content_or_ref", "agent_session_turns", schema="core"
    )
    op.alter_column(
        "agent_session_turns", "content", existing_type=sa.Text(), nullable=False, schema="core"
    )
    op.drop_column("agent_session_turns", "content_ref", schema="core")
