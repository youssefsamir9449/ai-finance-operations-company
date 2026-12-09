"""A prepared transaction names the extraction that produced it

Founder decision 2026-12-09. A draft used to point only at its document, which
answers "where did this come from" but not "which reading of it produced this
number". A document can be read more than once, and a later extraction can
disagree with an earlier one; without the extraction reference, the review path
cannot say which reading a figure came from.

So ``finance.transaction_staging.extraction_id`` references
``docs.document_extractions(id)``. It is nullable on purpose: a draft keyed by
hand, or produced before this column existed, has no extraction and must not be
invented one. On delete it is SET NULL rather than CASCADE: removing an
extraction must not remove the transactions that were prepared from it, and a
draft with no extraction is a visible fact rather than a silent deletion.

Revision ID: 0034_draft_extraction_reference
Revises: 0033_session_content_store
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0034_draft_extraction_reference"
down_revision = "0033_session_content_store"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "transaction_staging",
        sa.Column("extraction_id", sa.UUID(as_uuid=True), nullable=True),
        schema="finance",
    )
    op.create_foreign_key(
        "fk_transaction_staging_extraction",
        "transaction_staging",
        "document_extractions",
        ["extraction_id"],
        ["id"],
        source_schema="finance",
        referent_schema="docs",
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_transaction_staging_extraction_id",
        "transaction_staging",
        ["extraction_id"],
        schema="finance",
    )


def downgrade() -> None:
    op.drop_index("ix_transaction_staging_extraction_id", "transaction_staging", schema="finance")
    op.drop_constraint(
        "fk_transaction_staging_extraction", "transaction_staging", schema="finance", type_="foreignkey"
    )
    op.drop_column("transaction_staging", "extraction_id", schema="finance")
