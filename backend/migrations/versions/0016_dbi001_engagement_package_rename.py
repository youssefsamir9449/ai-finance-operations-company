"""Rename core.engagements.package_id to the DBI-001 name service_package_id."""
from __future__ import annotations

from alembic import op

revision = "0016_engagement_package_rename"
down_revision = "0015_dbi001_core_renames"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("engagements", "package_id", new_column_name="service_package_id", schema="core")


def downgrade() -> None:
    op.alter_column("engagements", "service_package_id", new_column_name="package_id", schema="core")
