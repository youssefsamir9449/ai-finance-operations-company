"""UUIDv7 primary keys (Database Implementation Blueprint).

PostgreSQL 19 ships ``uuidv7()`` and ``uuid_extract_timestamp()``. This
migration installs the same function for servers that do not have it (the
sandbox test server is 16) and then points every primary key at it, so the
schema behaves identically on 16 and 19. On 19 the shim is skipped and the
native function is used.

Primary keys move from random UUIDv4 to time-ordered UUIDv7: keys sort by
creation time, which keeps inserts at the end of the B-tree for the append-only
event and audit tables.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.core.uuidv7 import ensure_uuidv7

revision = "0005_uuidv7_primary_keys"
down_revision = "0004_task_workflow_engine"
branch_labels = None
depends_on = None

SET_DEFAULTS = """
DO $$
DECLARE
    target record;
BEGIN
    FOR target IN
        SELECT c.table_schema, c.table_name
        FROM information_schema.columns c
        JOIN information_schema.tables t
          ON t.table_schema = c.table_schema AND t.table_name = c.table_name
        WHERE c.column_name = 'id'
          AND c.table_schema IN ('public', 'core', 'identity', 'security', 'ops', 'docs', 'knowledge', 'finance', 'integrations', 'audit', 'monitoring', 'app')
          AND t.table_type = 'BASE TABLE'
    LOOP
        EXECUTE format(
            'ALTER TABLE %I.%I ALTER COLUMN id SET DEFAULT uuidv7()',
            target.table_schema, target.table_name
        );
    END LOOP;
END $$;
"""


def upgrade() -> None:
    bind = op.get_bind()
    ensure_uuidv7(bind)
    op.execute(SET_DEFAULTS)


def downgrade() -> None:
    op.execute(
        """
        DO $$
        DECLARE
            target record;
        BEGIN
            FOR target IN
                SELECT c.table_schema, c.table_name
                FROM information_schema.columns c
                JOIN information_schema.tables t
                  ON t.table_schema = c.table_schema AND t.table_name = c.table_name
                WHERE c.column_name = 'id'
                  AND c.table_schema IN ('public', 'core', 'identity', 'security', 'ops', 'docs', 'knowledge', 'finance', 'integrations', 'audit', 'monitoring', 'app')
                  AND t.table_type = 'BASE TABLE'
            LOOP
                EXECUTE format(
                    'ALTER TABLE %I.%I ALTER COLUMN id SET DEFAULT gen_random_uuid()',
                    target.table_schema, target.table_name
                );
            END LOOP;
        END $$;
        """
    )
