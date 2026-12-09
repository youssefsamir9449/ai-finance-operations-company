"""The five emergency kill switch controls (TIS-001 Part 14.6).

Each control is a row so the Founder can engage it from the application while
the agent orchestration layer is broken. The rows are seeded in the released
state: the control list is stated by TIS-001, so seeding the five codes is not
an invented business rule.

Revision ID: 0022_security_controls
Revises: 0021_pack_catalogue
"""
from __future__ import annotations

from alembic import op

revision = "0022_security_controls"
down_revision = "0021_pack_catalogue"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"

CONTROLS = (
    "GLOBAL_EXTERNAL_ACTIONS_DISABLED",
    "FINANCIAL_POSTING_DISABLED",
    "CLIENT_OPERATIONS_PAUSED",
    "AGENT_RUNTIME_PAUSED",
    "INTEGRATIONS_DISABLED",
)


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE security.system_controls (
            control_code VARCHAR(60) PRIMARY KEY,
            engaged BOOLEAN NOT NULL DEFAULT false,
            reason TEXT,
            engaged_by UUID REFERENCES identity.users(id) ON DELETE SET NULL,
            engaged_at TIMESTAMPTZ,
            released_by UUID REFERENCES identity.users(id) ON DELETE SET NULL,
            released_at TIMESTAMPTZ,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )
    values = ", ".join(f"('{code}', false)" for code in CONTROLS)
    op.execute(
        f"INSERT INTO security.system_controls (control_code, engaged) VALUES {values} "
        f"ON CONFLICT (control_code) DO NOTHING"
    )
    op.execute(
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON security.system_controls TO {RUNTIME_ROLE}"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS security.system_controls")
