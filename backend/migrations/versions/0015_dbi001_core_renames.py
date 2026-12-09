"""Core table renames to the DBI-001 names.

The gap migration added the document's columns empty; this one fills each from
its old column (casting through text so the target column's own type decides)
and drops the old column. Tables: core.contracts, core.service_packages,
core.client_entities, core.agent_roles.
"""
from __future__ import annotations

from alembic import op

revision = "0015_dbi001_core_renames"
down_revision = "0014_dbi001_approvals"
branch_labels = None
depends_on = None

FILL = (
    ("core", "contracts", "signed_date", "signed_on"),
    ("core", "contracts", "start_date", "effective_from"),
    ("core", "contracts", "end_date", "effective_to"),
    ("core", "contracts", "contract_document_id", "document_reference"),
    ("core", "contracts", "contract_number", "reference"),
    ("core", "contracts", "contract_status", "status"),
    ("core", "service_packages", "package_code", "code"),
    ("core", "service_packages", "package_name", "name"),
    ("core", "client_entities", "accounting_framework", "reporting_framework"),
    ("core", "agent_roles", "manager_agent_code", "reports_to_code"),
)

_UPGRADE = """
DO $mig$
DECLARE
    r record;
    target_type text;
BEGIN
    FOR r IN
        SELECT * FROM (VALUES %s) AS v(sch, tbl, new_col, old_col)
    LOOP
        SELECT format_type(a.atttypid, a.atttypmod) INTO target_type
          FROM pg_attribute a
          JOIN pg_class c ON c.oid = a.attrelid
          JOIN pg_namespace n ON n.oid = c.relnamespace
         WHERE n.nspname = r.sch AND c.relname = r.tbl AND a.attname = r.new_col;

        EXECUTE format(
            'UPDATE %%I.%%I SET %%I = (%%I::text)::%%s WHERE %%I IS NULL AND %%I IS NOT NULL',
            r.sch, r.tbl, r.new_col, r.old_col, target_type, r.new_col, r.old_col
        );
        EXECUTE format('ALTER TABLE %%I.%%I DROP COLUMN %%I', r.sch, r.tbl, r.old_col);
    END LOOP;
END
$mig$;
"""


def upgrade() -> None:
    values = ", ".join(
        "('%s', '%s', '%s', '%s')" % row for row in FILL
    )
    op.execute(_UPGRADE % values)


def downgrade() -> None:
    import sqlalchemy as sa

    for schema, table, new, old in FILL:
        op.add_column(table, sa.Column(old, sa.Text()), schema=schema)
        op.execute(f"UPDATE {schema}.{table} SET {old} = {new}::text")
