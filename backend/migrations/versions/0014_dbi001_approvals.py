"""ops.approval_requests and ops.approval_decisions as DBI-001 Part 13 states them.

The gap migration added the document's columns empty, so this one fills them from
the old names and drops the old columns: requested_action, risk_level,
approver_type and resolved_at on the request; approver_user_id, decision_reason
and authenticated_at on the decision.
"""
from __future__ import annotations

from alembic import op

revision = "0014_dbi001_approvals"
down_revision = "0013_dbi001_audit_events"
branch_labels = None
depends_on = None

FILL = (
    ("approval_requests", "requested_action", "proposed_action"),
    ("approval_requests", "risk_level", "risk_classification"),
    ("approval_requests", "approver_type", "required_decider"),
    ("approval_requests", "resolved_at", "decided_at"),
    ("approval_decisions", "approver_user_id", "decided_by_user_id"),
    ("approval_decisions", "decision_reason", "rationale"),
    ("approval_decisions", "authenticated_at", "decided_at"),
)


def upgrade() -> None:
    for table, new, old in FILL:
        op.execute(f"UPDATE ops.{table} SET {new} = {old} WHERE {new} IS NULL")
        op.drop_column(table, old, schema="ops")


def downgrade() -> None:
    import sqlalchemy as sa

    for table, new, old in FILL:
        op.add_column(table, sa.Column(old, sa.Text()), schema="ops")
        op.execute(f"UPDATE ops.{table} SET {old} = {new}")
