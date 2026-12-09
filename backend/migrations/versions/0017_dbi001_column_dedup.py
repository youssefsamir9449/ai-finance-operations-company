"""Rename the last duplicated columns to their DBI-001 names.

Each documented column already existed but empty while the live data sat in the
undocumented twin: agent_roles.status, agent_versions.approval_status,
permission_catalog.code and permission_catalog.action_category. The value moves
to the documented column and the twin is dropped.
"""
from __future__ import annotations

from alembic import op

revision = "0017_dbi001_column_dedup"
down_revision = "0016_engagement_package_rename"
branch_labels = None
depends_on = None

FILL = (
    ("core", "agent_roles", "role_status", "status"),
    ("core", "agent_versions", "status", "approval_status"),
    ("security", "permission_catalog", "permission_code", "code"),
    ("security", "permission_catalog", "action", "action_category"),
)

UPGRADE = """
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
    values = ", ".join("('%s', '%s', '%s', '%s')" % row for row in FILL)
    op.execute(UPGRADE % values)


def downgrade() -> None:
    import sqlalchemy as sa

    def _restore(schema: str, table: str, old: str, new: str) -> None:
        op.add_column(table, sa.Column(old, sa.Text()), schema=schema)
        op.execute(f"UPDATE {schema}.{table} SET {old} = {new}::text")

    for schema, table, new, old in FILL:
        _restore(schema, table, old, new)
