"""The approved mapping key, and the chart of accounts a rule is validated against

Founder decision 2026-12-09 (WhatsApp, binding for the MVP):

    key: client_id + entity_id + transaction_type + proposed_account_code + currency_code
    client_id and entity_id mandatory, never shared between clients or entities
    currency_code NULL means "all currencies"; a currency-specific rule wins
    UNIQUE NULLS NOT DISTINCT on that key, so two general rules cannot both exist
    debit_account_code and credit_account_code mandatory on the rule itself
    a rule is not usable until it is approved AND its accounts are validated
    against that client's chart of accounts
    creator, approver, timestamps and a rule status are kept

What this migration does, and why it is forward-only:

* It refuses to run at all if ``finance.account_code_mappings`` holds a single
  row, so nothing can be lost by the reshape. The table is empty by
  construction: the API has refused to record a rule since 0024.
* It adds ``finance.client_accounts``: the client's chart of accounts, which the
  approval rule needs something to validate against. It is a table beyond
  DBI-001, recorded in docs/dbi-001-additions.md, and it is a table rather than a
  foreign key because a rule names account codes a client may add later.
* It adds ``uq_client_entities_client_id_id`` so a mapping rule can carry a
  composite foreign key to (client_id, id): a rule cannot name another client's
  legal entity even if someone writes the wrong uuid.
* No existing financial record is touched: no update, no delete, no backfill.

Revision ID: 0031_mapping_rules_v2
Revises: 0030_consumed_events
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0031_mapping_rules_v2"
down_revision = "0030_consumed_events"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"

TENANT_PREDICATE = (
    "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on' "
    "OR client_id = nullif(current_setting('app.tenant_id', true), '')::uuid"
)

GUARD = """
DO $$
BEGIN
    IF to_regclass('finance.account_code_mappings') IS NOT NULL
       AND EXISTS (SELECT 1 FROM finance.account_code_mappings) THEN
        RAISE EXCEPTION
            'finance.account_code_mappings is not empty; the reshape refuses to drop data';
    END IF;
END $$;
"""


def upgrade() -> None:
    op.execute(GUARD)

    # A composite key a mapping rule can point at, so the entity is proven to
    # belong to the same client rather than merely referenced.
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_client_entities_client_id_id "
        "ON core.client_entities (client_id, id)"
    )

    op.create_table(
        "client_accounts",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("entity_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("account_code", sa.String(50), nullable=False),
        sa.Column("account_name", sa.String(200), nullable=True),
        sa.Column("source_reference", sa.String(200), nullable=True),
        sa.Column("created_by", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["client_id"], ["core.clients.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["client_id", "entity_id"],
            ["core.client_entities.client_id", "core.client_entities.id"],
            name="fk_client_accounts_entity",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint("length(trim(account_code)) > 0", name="ck_client_account_code"),
        schema="finance",
    )
    op.execute(
        "ALTER TABLE finance.client_accounts ADD CONSTRAINT uq_client_account_key "
        "UNIQUE NULLS NOT DISTINCT (client_id, entity_id, account_code)"
    )

    # The approved shape. The v1 table cannot express it: no entity, no
    # transaction_type, no proposed code, one account per side row.
    op.drop_table("account_code_mappings", schema="finance")
    op.create_table(
        "account_code_mappings",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("entity_id", sa.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("transaction_type", sa.String(50), nullable=False),
        sa.Column("proposed_account_code", sa.String(50), nullable=False),
        sa.Column("currency_code", sa.CHAR(3), nullable=True),
        sa.Column("debit_account_code", sa.String(50), nullable=False),
        sa.Column("credit_account_code", sa.String(50), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("source_reference", sa.String(200), nullable=True),
        sa.Column("created_by", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("approved_by", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["client_id"], ["core.clients.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["client_id", "entity_id"],
            ["core.client_entities.client_id", "core.client_entities.id"],
            name="fk_account_mapping_entity",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'approved', 'retired')", name="ck_account_mapping_status"
        ),
        sa.CheckConstraint(
            # An approved rule records who approved it and when. A draft cannot
            # claim an approval it does not have. A retired rule keeps whatever
            # record it earned: retired from draft, or retired after approval.
            "(status <> 'approved' OR (approved_by IS NOT NULL AND approved_at IS NOT NULL))"
            " AND (status <> 'draft' OR (approved_by IS NULL AND approved_at IS NULL))",
            name="ck_account_mapping_approval_recorded",
        ),
        sa.CheckConstraint(
            "currency_code IS NULL OR char_length(currency_code) = 3",
            name="ck_account_mapping_currency",
        ),
        sa.CheckConstraint(
            "length(trim(debit_account_code)) > 0 AND length(trim(credit_account_code)) > 0",
            name="ck_account_mapping_accounts_present",
        ),
        schema="finance",
    )
    op.execute(
        "ALTER TABLE finance.account_code_mappings ADD CONSTRAINT uq_account_code_mapping_key "
        "UNIQUE NULLS NOT DISTINCT "
        "(client_id, entity_id, transaction_type, proposed_account_code, currency_code)"
    )

    for table in ("client_accounts", "account_code_mappings"):
        op.execute(f"ALTER TABLE finance.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE finance.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON finance.{table} "
            f"USING ({TENANT_PREDICATE}) WITH CHECK ({TENANT_PREDICATE})"
        )
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON finance.{table} TO {RUNTIME_ROLE}")


def downgrade() -> None:
    for table in ("client_accounts", "account_code_mappings"):
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON finance.{table}")
        op.drop_table(table, schema="finance")

    # The v1 shape, exactly as 0024 built it, so a downgrade lands somewhere real.
    op.create_table(
        "account_code_mappings",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column("client_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("currency", sa.CHAR(3), nullable=True),
        sa.Column("source_field", sa.String(50), nullable=False),
        sa.Column("source_value", sa.String(150), nullable=False),
        sa.Column("side", sa.String(10), nullable=False),
        sa.Column("account_code", sa.String(100), nullable=False),
        sa.Column("source_reference", sa.String(200), nullable=True),
        sa.Column("created_by", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("side IN ('debit', 'credit')", name="ck_account_mapping_side"),
        schema="finance",
    )
    op.execute("ALTER TABLE finance.account_code_mappings ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE finance.account_code_mappings FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON finance.account_code_mappings "
        f"USING ({TENANT_PREDICATE}) WITH CHECK ({TENANT_PREDICATE})"
    )
    op.execute(
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON finance.account_code_mappings TO {RUNTIME_ROLE}"
    )
