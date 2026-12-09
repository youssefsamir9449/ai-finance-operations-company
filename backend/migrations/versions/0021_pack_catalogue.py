"""The service catalogue and package price tables from the Database Build Pack v1.0

The pack (``sql/migrations/0001_core.sql``, executed and recorded in
``docs/pack-v1-diff.md``) separates the service catalogue, the package-to-service
links and the package price ranges from the package itself. DBI-001 has only
``core.service_packages``. The pack is newer and more specific here, so its three
tables are adopted as it states them.

Two column changes follow from the same source: ``package_code`` widens to the
pack's 60 characters, and the package columns take the pack's CHECK constraints
(market is EG or INTERNATIONAL, transaction and bank account allowances are not
negative).

``core.package_prices`` is created and left empty: the pack seeds no prices, and
no price is invented here.

Revision ID: 0021_pack_catalogue
Revises: 0020_runtime_grants
"""
from __future__ import annotations

from alembic import op

revision = "0021_pack_catalogue"
down_revision = "0020_runtime_grants"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"


def _add_check(table: str, name: str, condition: str) -> None:
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = '{name}'
            ) THEN
                ALTER TABLE {table} ADD CONSTRAINT {name} CHECK ({condition});
            END IF;
        END
        $$;
        """
    )


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE core.service_catalog (
            id UUID PRIMARY KEY DEFAULT uuidv7(),
            service_code VARCHAR(50) NOT NULL UNIQUE,
            service_name VARCHAR(150) NOT NULL,
            service_category VARCHAR(100) NOT NULL,
            description TEXT,
            status VARCHAR(20) NOT NULL DEFAULT 'active'
        )
        """
    )
    op.execute(
        """
        CREATE TABLE core.package_services (
            id UUID PRIMARY KEY DEFAULT uuidv7(),
            package_id UUID NOT NULL REFERENCES core.service_packages(id),
            service_id UUID NOT NULL REFERENCES core.service_catalog(id),
            included BOOLEAN NOT NULL DEFAULT true,
            configuration JSONB NOT NULL DEFAULT '{}'::jsonb,
            UNIQUE(package_id, service_id)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE core.package_prices (
            id UUID PRIMARY KEY DEFAULT uuidv7(),
            package_id UUID NOT NULL REFERENCES core.service_packages(id),
            country_code CHAR(2),
            currency CHAR(3) NOT NULL,
            minimum_monthly_fee NUMERIC(18,2) NOT NULL CHECK (minimum_monthly_fee >= 0),
            maximum_monthly_fee NUMERIC(18,2) NOT NULL CHECK (maximum_monthly_fee >= minimum_monthly_fee),
            effective_from DATE NOT NULL,
            effective_until DATE,
            status VARCHAR(20) NOT NULL DEFAULT 'draft',
            CHECK (effective_until IS NULL OR effective_until >= effective_from)
        )
        """
    )

    op.execute("ALTER TABLE core.service_packages ALTER COLUMN package_code TYPE VARCHAR(60)")
    _add_check("core.service_packages", "ck_service_packages_market", "market IN ('EG', 'INTERNATIONAL')")
    _add_check("core.service_packages", "ck_service_packages_transactions", "included_transactions >= 0")
    _add_check("core.service_packages", "ck_service_packages_bank_accounts", "included_bank_accounts >= 0")

    # The pack scopes knowledge versions to a client; DBI-001 does not name the column.
    op.execute(
        "ALTER TABLE knowledge.knowledge_versions "
        "ADD COLUMN IF NOT EXISTS client_id UUID REFERENCES core.clients(id)"
    )

    # The pack's run record names the agent role directly. It is derived from the
    # version for existing rows, then made mandatory as the pack states it.
    op.execute("ALTER TABLE ops.agent_runs ADD COLUMN IF NOT EXISTS agent_role_id UUID")
    op.execute(
        """
        UPDATE ops.agent_runs r
        SET agent_role_id = v.agent_role_id
        FROM core.agent_versions v
        WHERE v.id = r.agent_version_id AND r.agent_role_id IS NULL
        """
    )
    op.execute("ALTER TABLE ops.agent_runs ALTER COLUMN agent_role_id SET NOT NULL")
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_agent_runs_agent_role_id') THEN
                ALTER TABLE ops.agent_runs
                    ADD CONSTRAINT fk_agent_runs_agent_role_id
                    FOREIGN KEY (agent_role_id) REFERENCES core.agent_roles(id);
            END IF;
        END
        $$;
        """
    )

    for table in ("core.service_catalog", "core.package_services", "core.package_prices"):
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO {RUNTIME_ROLE}")


def downgrade() -> None:
    op.execute("ALTER TABLE ops.agent_runs DROP CONSTRAINT IF EXISTS fk_agent_runs_agent_role_id")
    op.execute("ALTER TABLE ops.agent_runs DROP COLUMN IF EXISTS agent_role_id")
    op.execute("ALTER TABLE knowledge.knowledge_versions DROP COLUMN IF EXISTS client_id")
    op.execute("ALTER TABLE core.service_packages DROP CONSTRAINT IF EXISTS ck_service_packages_market")
    op.execute("ALTER TABLE core.service_packages DROP CONSTRAINT IF EXISTS ck_service_packages_transactions")
    op.execute("ALTER TABLE core.service_packages DROP CONSTRAINT IF EXISTS ck_service_packages_bank_accounts")
    op.execute("DROP TABLE IF EXISTS core.package_prices")
    op.execute("DROP TABLE IF EXISTS core.package_services")
    op.execute("DROP TABLE IF EXISTS core.service_catalog")
