"""The two catalogue keys DBI-001 states as UNIQUE, enforced by the database

DBI-001 Part 5.4 and Part 16.5 write ``package_code VARCHAR(50) NOT NULL UNIQUE``
and ``permission_code VARCHAR(150) NOT NULL UNIQUE``. The models say the same
thing. The database enforced neither, which is the same defect as the task code:
a claim of uniqueness that only one of the three descriptions makes true.

``package_code`` is deliberately nullable here. The seeder leaves every
commercial field of a package empty because the blueprint names the packages
without stating their codes, markets or prices, and it refuses to write a row
until the founder states them. A unique index still permits several NULL codes,
so the stated uniqueness is enforced without inventing the missing values.

``permission_catalog.risk_level`` is *not* made NOT NULL, although DBI-001 states
it that way: nothing in the application sets it, so every existing row holds
NULL and the constraint would fail. That gap is reported as an open question
rather than filled with a value no document states.

Revision ID: 0036_catalogue_uniqueness
Revises: 0035_task_code_uniqueness
"""
from __future__ import annotations

from alembic import op

revision = "0036_catalogue_uniqueness"
down_revision = "0035_task_code_uniqueness"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE security.permission_catalog "
        "ALTER COLUMN permission_code SET NOT NULL, "
        "ALTER COLUMN resource SET NOT NULL, "
        "ALTER COLUMN action SET NOT NULL"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_permission_catalog_code "
        "ON security.permission_catalog (permission_code)"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_service_packages_code "
        "ON core.service_packages (package_code)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS core.uq_service_packages_code")
    op.execute("DROP INDEX IF EXISTS security.uq_permission_catalog_code")
    op.execute(
        "ALTER TABLE security.permission_catalog "
        "ALTER COLUMN permission_code DROP NOT NULL, "
        "ALTER COLUMN resource DROP NOT NULL, "
        "ALTER COLUMN action DROP NOT NULL"
    )
