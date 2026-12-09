"""Department head bound by agent_code (Database Implementation Blueprint).

Seed order, as the document states it: departments are inserted first without a
head, the 81 agent roles follow, and the head is bound afterwards with an UPDATE
by ``department_code``. This foreign key is what makes that order real: a
department cannot name a head that no agent role has yet. The reference moves to
``core.departments``/``core.agent_roles`` when the multi-schema rebuild lands.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006_department_head_agent"
down_revision = "0005_uuidv7_primary_keys"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("departments", sa.Column("head_agent_code", sa.String(16), nullable=True), schema="core")
    op.create_foreign_key(
        "fk_department_head_agent",
        "departments",
        "agent_roles",
        ["head_agent_code"],
        ["agent_code"],
        source_schema="core",
        referent_schema="core",
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_department_head_agent", "departments", schema="core", type_="foreignkey")
    op.drop_column("departments", "head_agent_code", schema="core")
