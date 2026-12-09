"""Client support tickets (TIS-001 Part 8.4 item 6, Part 15.2 /client/support)

TIS-001 names support tickets as a portal function and lists the route but gives
no columns, so the minimum the record needs is a client, a subject, a body, who
opened it, a status and the two notes. The internal note exists because Part 8.4
says a client must never see internal discussion: the client-facing response
omits it, and the column is never selected for a portal caller.

Not in DBI-001; recorded in docs/dbi-001-additions.md.

Revision ID: 0026_support_requests
Revises: 0025_transaction_status
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0026_support_requests"
down_revision = "0025_transaction_status"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"

TENANT_PREDICATE = (
    "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on' "
    "OR client_id = nullif(current_setting('app.tenant_id', true), '')::uuid"
)


def upgrade() -> None:
    op.create_table(
        "support_requests",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column(
            "client_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.clients.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("subject", sa.String(200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default=sa.text("'open'")),
        sa.Column("opened_by", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("opened_by_client_user", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("client_note", sa.Text(), nullable=True),
        sa.Column("internal_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('open', 'in_progress', 'resolved', 'closed')",
            name="ck_support_request_status",
        ),
        schema="core",
    )
    op.execute("ALTER TABLE core.support_requests ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE core.support_requests FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON core.support_requests "
        f"USING ({TENANT_PREDICATE}) WITH CHECK ({TENANT_PREDICATE})"
    )
    op.execute(
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON core.support_requests TO {RUNTIME_ROLE}"
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON core.support_requests")
    op.drop_table("support_requests", schema="core")
