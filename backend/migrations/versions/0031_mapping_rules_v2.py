"""Mapping rules on the approved key, the client chart, and the rule lifecycle

Founder decision 2026-12-09, second revision. What changed from the first draft
of this migration, and why:

* The unique key is a **partial** index over ``draft`` and ``approved`` only.
  A plain unique key included retired rules, so a retired rule blocked its own
  replacement at the same key. History is now allowed to accumulate; the present
  is not.
* ``retired_by`` and ``retired_at`` live on the row, mandatory when the status is
  ``retired`` and NULL otherwise, and are never cleared or rewritten. The audit
  log keeps the detailed history; the row answers "who retired it, when" without
  reading the log.
* Creation and approval are separated by the database, not only by the API: a
  row is inserted as ``draft``, ``created_by`` and ``approved_by`` reference real
  identities in ``identity.users``, and the same person cannot be both.
* ``created_by`` is NOT NULL. An unattributed rule is not a rule.
* Substantive edits to an approved rule are refused unless the same update
  returns the rule to ``draft``, which also requires clearing the approval
  columns. There is no path that edits an approved rule in place.
* ``finance.transaction_staging`` keeps the provenance of the FO-05 proposal
  (source, confidence, evidence) and the external system's own code as separate
  source evidence, and records when a transaction needs a distribution rather
  than a single debit and credit.
* The downgrade refuses to run once either table holds a row. It is a schema
  reversal for an empty database, not a rollback story.

Runtime names, settled against the chain rather than against a document: the nine
migrations that create policies read ``app.tenant_id`` and ``app.corporate_scope``
(12 occurrences), the runtime role granted in every one of them is ``acos_app``,
``infrastructure/docker/init/01-runtime-role.sh`` creates ``acos_app``,
``acos_reporting``, ``acos_backup`` and ``acos_integration``, and the application
sets exactly those two settings (``backend/app/core/database.py``). No migration,
script or code path in this repository mentions ``app.current_client_id``,
``app.actor_type`` or the ``aifo_*_runtime`` roles; they appear only in the
Database Build Pack's own DDL and in ``docs/pack-v1-diff.md``, which recorded the
divergence when the pack was compared. This migration therefore uses the shipped
names. The pack is stale against the schema that runs, and building a second
authorization path to match it would be the actual mistake.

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

# The guard runs before anything is dropped: a reshape cannot convert one row per
# side into one rule per key without inventing pairings, so it refuses instead.
REFUSE_IF_POPULATED = """
DO $$
BEGIN
    IF to_regclass('finance.account_code_mappings') IS NOT NULL
       AND EXISTS (SELECT 1 FROM finance.account_code_mappings) THEN
        RAISE EXCEPTION
            'finance.account_code_mappings is not empty; the reshape refuses to drop data';
    END IF;
END $$;
"""

# The lifecycle is a state machine, and it is cheaper to enforce it in one place
# than to trust every caller to remember it.
LIFECYCLE = """
(status = 'draft' AND approved_by IS NULL AND approved_at IS NULL
                AND retired_by IS NULL AND retired_at IS NULL)
 OR (status = 'approved' AND approved_by IS NOT NULL AND approved_at IS NOT NULL
                AND retired_by IS NULL AND retired_at IS NULL)
 OR (status = 'retired' AND retired_by IS NOT NULL AND retired_at IS NOT NULL)
"""

GUARD_FUNCTION = """
CREATE OR REPLACE FUNCTION finance.account_code_mapping_guard() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.status <> 'draft' THEN
            RAISE EXCEPTION
                'a mapping rule is created as a draft; approval is a separate act by another person';
        END IF;
        RETURN NEW;
    END IF;

    IF NEW.created_by IS DISTINCT FROM OLD.created_by
       OR NEW.created_at IS DISTINCT FROM OLD.created_at
       OR NEW.client_id IS DISTINCT FROM OLD.client_id
       OR NEW.entity_id IS DISTINCT FROM OLD.entity_id THEN
        RAISE EXCEPTION
            'the identity and scope of a mapping rule are immutable; record a new rule instead';
    END IF;

    IF OLD.status = 'retired' AND NEW.status <> 'retired' THEN
        RAISE EXCEPTION
            'a retired rule cannot be revived; record a new rule for the same key';
    END IF;

    IF OLD.approved_by IS NOT NULL
       AND (NEW.approved_by IS DISTINCT FROM OLD.approved_by
            OR NEW.approved_at IS DISTINCT FROM OLD.approved_at) THEN
        RAISE EXCEPTION 'the approval record of a rule is never cleared or rewritten';
    END IF;

    IF OLD.retired_by IS NOT NULL
       AND (NEW.retired_by IS DISTINCT FROM OLD.retired_by
            OR NEW.retired_at IS DISTINCT FROM OLD.retired_at) THEN
        RAISE EXCEPTION 'the retirement record of a rule is never cleared or rewritten';
    END IF;

    IF OLD.status = 'approved' AND NEW.status = 'approved'
       AND (NEW.transaction_type IS DISTINCT FROM OLD.transaction_type
            OR NEW.proposed_account_code IS DISTINCT FROM OLD.proposed_account_code
            OR NEW.currency_code IS DISTINCT FROM OLD.currency_code
            OR NEW.debit_account_code IS DISTINCT FROM OLD.debit_account_code
            OR NEW.credit_account_code IS DISTINCT FROM OLD.credit_account_code) THEN
        RAISE EXCEPTION
            'a substantive change to an approved rule must return it to draft and be approved again';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
"""

V1_UNIQUE_INDEXES = (
    ("uq_account_mapping_global", "client_id IS NULL AND currency IS NULL",
     "source_field, source_value, side"),
    ("uq_account_mapping_client", "client_id IS NOT NULL AND currency IS NULL",
     "client_id, source_field, source_value, side"),
    ("uq_account_mapping_currency", "client_id IS NULL AND currency IS NOT NULL",
     "currency, source_field, source_value, side"),
    ("uq_account_mapping_client_currency", "client_id IS NOT NULL AND currency IS NOT NULL",
     "client_id, currency, source_field, source_value, side"),
)

# The downgrade refuses once either table holds a row. Exposed as a constant so a
# test can prove the guard against a database that does hold one.
REFUSE_DOWNGRADE_WITH_DATA = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM finance.account_code_mappings)
       OR EXISTS (SELECT 1 FROM finance.client_accounts) THEN
        RAISE EXCEPTION
            'refusing to downgrade: mapping rules or chart accounts exist; restore a backup or write a corrective migration';
    END IF;
END $$;
"""

STAGING_COLUMNS = (
    ("proposed_account_source", sa.String(100)),
    ("proposed_account_confidence", sa.Numeric(5, 4)),
    ("proposed_account_evidence", sa.dialects.postgresql.JSONB()),
    ("external_account_code", sa.String(100)),
    ("external_account_code_source", sa.String(200)),
    ("requires_distribution", sa.Boolean()),
)


def _isolate(table: str, grants: str) -> None:
    op.execute(f"ALTER TABLE finance.{table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE finance.{table} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON finance.{table} "
        f"USING ({TENANT_PREDICATE}) WITH CHECK ({TENANT_PREDICATE})"
    )
    op.execute(f"GRANT {grants} ON finance.{table} TO {RUNTIME_ROLE}")


def upgrade() -> None:
    op.execute(REFUSE_IF_POPULATED)

    # The composite foreign keys below need a unique target on the parent side.
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_client_entities_client_id_id "
        "ON core.client_entities (client_id, id)"
    )

    op.create_table(
        "client_accounts",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column(
            "client_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.clients.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        # NULL means the account is available to every legal entity of the client.
        # An entity-specific row takes precedence when both exist.
        sa.Column("entity_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("account_code", sa.String(50), nullable=False),
        sa.Column("account_name", sa.String(200), nullable=True),
        sa.Column("source_reference", sa.String(200), nullable=True),
        sa.Column(
            "created_by",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("identity.users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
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
    # The chart's code is immutable through the application: a wrong code is a new
    # row, never an edit that silently changes what an approved rule points at.
    _isolate("client_accounts", "SELECT, INSERT, UPDATE (account_name, source_reference)")

    op.drop_table("account_code_mappings", schema="finance")

    op.create_table(
        "account_code_mappings",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column(
            "client_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.clients.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("entity_id", sa.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("transaction_type", sa.String(50), nullable=False),
        sa.Column("proposed_account_code", sa.String(50), nullable=False),
        sa.Column("currency_code", sa.CHAR(3), nullable=True),
        sa.Column("debit_account_code", sa.String(50), nullable=False),
        sa.Column("credit_account_code", sa.String(50), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default=sa.text("'draft'")),
        sa.Column("source_reference", sa.String(200), nullable=True),
        sa.Column(
            "created_by",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("identity.users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "approved_by",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("identity.users.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "retired_by",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("identity.users.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("retired_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["client_id", "entity_id"],
            ["core.client_entities.client_id", "core.client_entities.id"],
            name="fk_account_mapping_entity",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint("status IN ('draft', 'approved', 'retired')", name="ck_account_mapping_status"),
        sa.CheckConstraint(LIFECYCLE, name="ck_account_mapping_lifecycle"),
        sa.CheckConstraint(
            "approved_by IS NULL OR approved_by <> created_by",
            name="ck_account_mapping_separation",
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
    # One current rule per key. Retired rules keep their history and are outside
    # the index, so a replacement can be recorded at the same key.
    op.execute(
        "CREATE UNIQUE INDEX uq_account_mapping_active_key "
        "ON finance.account_code_mappings "
        "(client_id, entity_id, transaction_type, proposed_account_code, currency_code) "
        "NULLS NOT DISTINCT WHERE status IN ('draft', 'approved')"
    )

    op.execute(GUARD_FUNCTION)
    op.execute(
        "CREATE TRIGGER account_code_mapping_guard "
        "BEFORE INSERT OR UPDATE ON finance.account_code_mappings "
        "FOR EACH ROW EXECUTE FUNCTION finance.account_code_mapping_guard()"
    )

    # Column-level UPDATE grants: the app can move a rule through its lifecycle,
    # and cannot touch the identity or the timestamps that record it.
    _isolate(
        "account_code_mappings",
        "SELECT, INSERT, UPDATE (status, approved_by, approved_at, retired_by, retired_at, "
        "transaction_type, proposed_account_code, currency_code, debit_account_code, "
        "credit_account_code, source_reference)",
    )

    # Provenance of the FO-05 proposal, and the external system's own code kept as
    # evidence beside it rather than replacing it.
    for name, column in STAGING_COLUMNS:
        op.add_column("transaction_staging", sa.Column(name, column, nullable=True), schema="finance")
    op.execute("UPDATE finance.transaction_staging SET requires_distribution = false")
    op.execute("ALTER TABLE finance.transaction_staging ALTER COLUMN requires_distribution SET NOT NULL")
    op.execute("ALTER TABLE finance.transaction_staging ALTER COLUMN requires_distribution SET DEFAULT false")
    op.create_check_constraint(
        "ck_transaction_staging_confidence",
        "transaction_staging",
        "proposed_account_confidence IS NULL OR "
        "(proposed_account_confidence >= 0 AND proposed_account_confidence <= 1)",
        schema="finance",
    )


def downgrade() -> None:
    # A schema reversal for an empty database. With rows in either table this
    # refuses: dropping them would delete chart data and rule history, and a
    # restore or a corrective migration is the honest way back from that.
    #
    # The scope is switched on first because row level security is FORCEd on both
    # tables: without it the guard's own EXISTS queries see nothing, and a guard
    # that cannot see the rows it protects is worse than no guard at all.
    op.execute("SELECT set_config('app.corporate_scope', 'on', true)")
    op.execute(REFUSE_DOWNGRADE_WITH_DATA)

    op.drop_constraint("ck_transaction_staging_confidence", "transaction_staging", schema="finance")
    for name, _ in STAGING_COLUMNS:
        op.drop_column("transaction_staging", name, schema="finance")

    op.execute("DROP TRIGGER IF EXISTS account_code_mapping_guard ON finance.account_code_mappings")
    op.execute("DROP FUNCTION IF EXISTS finance.account_code_mapping_guard()")
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON finance.account_code_mappings")
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON finance.client_accounts")
    op.drop_table("account_code_mappings", schema="finance")
    op.drop_table("client_accounts", schema="finance")

    # The v1 shape, exactly as 0024 built it, so a downgrade lands somewhere real.
    op.create_table(
        "account_code_mappings",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuidv7()")),
        sa.Column(
            "client_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("core.clients.id", ondelete="SET NULL"),
            nullable=True,
            index=True,
        ),
        sa.Column("currency", sa.CHAR(3), nullable=True),
        sa.Column("source_field", sa.String(50), nullable=False),
        sa.Column("source_value", sa.String(150), nullable=False),
        sa.Column("side", sa.String(10), nullable=False),
        sa.Column("account_code", sa.String(100), nullable=False),
        sa.Column("source_reference", sa.String(200), nullable=True),
        sa.Column("created_by", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("side IN ('debit', 'credit')", name="ck_account_mapping_side"),
        schema="finance",
    )
    for name, predicate, columns in V1_UNIQUE_INDEXES:
        op.execute(
            f"CREATE UNIQUE INDEX {name} ON finance.account_code_mappings ({columns}) "
            f"WHERE {predicate}"
        )
    _isolate("account_code_mappings", "SELECT, INSERT, UPDATE, DELETE")
