"""Every cost record carries its agent, client, model, category and provider.

TIS-001 Part 16.2 requires cost to be attributable. A nullable attribution column
means a cost can be recorded against nobody, which is how spend becomes
untraceable, so the columns become NOT NULL with the amount and currency, and a
CHECK keeps the amount from going negative: a run that used no tokens costs zero, and that is a fact worth keeping rather than an error.

Backfill: an existing row is only kept if it already names all of them. A row that
does not cannot be attributed by guessing, so the migration refuses rather than
inventing an owner. In every environment built so far the table is empty.

Revision ID: 0027_cost_attribution
Revises: 0026_support_requests
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0027_cost_attribution"
down_revision = "0026_support_requests"
branch_labels = None
depends_on = None

REQUIRED = ("client_id", "agent_instance_id", "model_name", "cost_category", "provider", "amount", "currency")


def upgrade() -> None:
    op.execute(
        """
        DO $$
        DECLARE unattributed integer;
        BEGIN
            SELECT count(*) INTO unattributed
              FROM monitoring.cost_records
             WHERE client_id IS NULL
                OR agent_instance_id IS NULL
                OR model_name IS NULL
                OR cost_category IS NULL
                OR provider IS NULL
                OR amount IS NULL
                OR currency IS NULL;
            IF unattributed > 0 THEN
                RAISE EXCEPTION
                    'cost_records holds % rows with no full attribution; attribute or archive them before migrating',
                    unattributed;
            END IF;
        END $$;
        """
    )
    for column in REQUIRED:
        op.alter_column(
            "cost_records",
            column,
            existing_type=sa.String(100) if column in ("model_name", "cost_category", "provider")
            else sa.Numeric(20, 8) if column == "amount"
            else sa.CHAR(3) if column == "currency"
            else sa.UUID(as_uuid=True),
            nullable=False,
            schema="monitoring",
        )
    op.create_check_constraint(
        "ck_cost_record_amount_not_negative", "cost_records", "amount >= 0", schema="monitoring"
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_cost_record_amount_not_negative", "cost_records", type_="check", schema="monitoring"
    )
    for column in REQUIRED:
        op.alter_column(
            "cost_records", column, nullable=True, schema="monitoring"
        )
