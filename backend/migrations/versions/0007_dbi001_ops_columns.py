"""DBI-001 column alignment for the ops tables.

Every column added here is one the document states and the code did not have.
Code columns the document does not name are kept and reported: they carry the
engine's lease, retry and version state, and dropping them would remove working
behaviour the document does not describe either.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007_dbi001_ops_columns"
down_revision = "0006_department_head_agent"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The task and workflow tables are created from the models, which now carry
    # every DBI-001 column, so this migration only adds the table the document
    # defines and the code did not have.
    op.create_table(
        "idempotency_records",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("actor_id", sa.UUID(as_uuid=True)),
        sa.Column("operation_code", sa.String(150), nullable=False),
        sa.Column("idempotency_key", sa.String(200), nullable=False),
        sa.Column("request_hash", sa.String(128)),
        sa.Column("response_reference", sa.UUID(as_uuid=True)),
        sa.Column("status", sa.String(30), nullable=False, server_default="in_progress"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("operation_code", "idempotency_key", name="uq_idempotency_operation_key"),
        schema="ops",
    )


def downgrade() -> None:
    op.drop_table("idempotency_records", schema="ops")
