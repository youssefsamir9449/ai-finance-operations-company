"""Task codes are allocated by the database, and unique by construction

Founder decision 2026-12-09. The generator counted rows and formatted
``TSK-{count+1:06d}``, and nothing in the schema made a code unique, so two
concurrent creates produced the same code and both were accepted. A duplicate
task code is not a cosmetic problem: it is how one task's work gets attributed to
another.

Two changes, and the second is the one that matters:

* A sequence allocates the number. ``nextval`` is atomic, so two transactions
  cannot receive the same value, and no application-level lock is involved.
* A unique index on ``task_code`` makes a duplicate impossible even if some future
  caller invents its own code. The sequence is how codes are produced; the index
  is the guarantee that they stay unique.

The sequence starts above the highest existing code, so the first code it hands
out cannot collide with a task that already exists.

Revision ID: 0035_task_code_uniqueness
Revises: 0034_draft_extraction_reference
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0035_task_code_uniqueness"
down_revision = "0034_draft_extraction_reference"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SEQUENCE IF NOT EXISTS ops.task_code_seq AS bigint START WITH 1")

    # Never hand out a number a task already carries. The existing codes look like
    # TSK-000123; anything that does not parse is simply not a floor for the
    # sequence, and the unique index below still covers it.
    op.execute(
        """
        SELECT setval(
            'ops.task_code_seq',
            GREATEST(
                (SELECT coalesce(max(NULLIF(regexp_replace(task_code, '\\D', '', 'g'), '')::bigint), 0)
                 FROM ops.tasks),
                1
            )
        )
        """
    )

    # The runtime role owns nothing and has no BYPASSRLS; it needs USAGE on the
    # sequence before nextval works at all (the same rule every new table follows).
    op.execute("GRANT USAGE, SELECT ON SEQUENCE ops.task_code_seq TO acos_app")

    op.create_index(
        "uq_task_code",
        "tasks",
        ["task_code"],
        unique=True,
        schema="ops",
    )


def downgrade() -> None:
    op.drop_index("uq_task_code", "tasks", schema="ops")
    op.execute("DROP SEQUENCE IF EXISTS ops.task_code_seq")
