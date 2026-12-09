"""Consumers record what they have already processed (TIS-001 Part 12.3 step 6).

Part 12.3 ends with "consumers process events idempotently". A queue can deliver
the same message twice - a publisher that published and then failed to record it
will publish again on the next pass - so the consumer needs a durable record of
what it has done. The primary key on the outbox event id is that record: the
second delivery cannot insert it, and the consumer stops there.

The table is a consumer's ledger, not a business record. It holds no payload, so
it cannot become a second copy of anything consequential.

Revision ID: 0030_consumed_events
Revises: 0029_session_resume
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0030_consumed_events"
down_revision = "0029_session_resume"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"


def upgrade() -> None:
    op.create_table(
        "consumed_events",
        sa.Column("event_id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column("event_type", sa.String(96), nullable=False),
        sa.Column("aggregate_type", sa.String(64), nullable=False),
        sa.Column("aggregate_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("handler", sa.String(96), nullable=False),
        sa.Column("outcome", sa.String(32), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "outcome IN ('processed', 'ignored')", name="ck_consumed_event_outcome"
        ),
        schema="ops",
    )
    op.execute(f"GRANT SELECT, INSERT ON ops.consumed_events TO {RUNTIME_ROLE}")


def downgrade() -> None:
    op.drop_table("consumed_events", schema="ops")
