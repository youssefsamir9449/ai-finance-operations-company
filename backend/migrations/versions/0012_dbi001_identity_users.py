"""identity.users as DBI-001 Part 4.1 states it.

display_name, user_type and identity_provider were added as empty columns by the
gap migration, so this one fills them from the old columns, drops full_name and
is_founder, makes the document's columns required, and adds its unique key on
(identity_provider, external_subject). The password hash stays as a documented
addition: local sign-in needs one and the document describes identity references.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0012_dbi001_identity_users"
down_revision = "0011_dbi001_checks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE identity.users SET display_name = full_name WHERE display_name IS NULL")
    op.execute("UPDATE identity.users SET display_name = email WHERE display_name IS NULL")
    op.alter_column(
        "users", "display_name", existing_type=sa.String(200), nullable=False, schema="identity"
    )
    op.execute(
        "UPDATE identity.users SET user_type = CASE WHEN is_founder THEN 'founder' ELSE 'client_user' END"
        " WHERE user_type IS NULL"
    )
    op.alter_column(
        "users", "user_type", existing_type=sa.String(30), nullable=False, schema="identity"
    )
    op.execute("UPDATE identity.users SET identity_provider = 'local' WHERE identity_provider IS NULL")
    op.alter_column(
        "users", "identity_provider", existing_type=sa.String(100), nullable=False, schema="identity"
    )
    op.execute("UPDATE identity.users SET external_subject = email WHERE external_subject IS NULL")
    op.alter_column(
        "users", "external_subject", existing_type=sa.String(255), nullable=False, schema="identity"
    )
    op.drop_column("users", "full_name", schema="identity")
    op.drop_column("users", "is_founder", schema="identity")
    op.create_unique_constraint(
        "uq_users_identity_provider_subject",
        "users",
        ["identity_provider", "external_subject"],
        schema="identity",
    )


def downgrade() -> None:
    op.drop_constraint("uq_users_identity_provider_subject", "users", schema="identity", type_="unique")
    op.add_column("users", sa.Column("full_name", sa.String(200)), schema="identity")
    op.add_column(
        "users",
        sa.Column("is_founder", sa.Boolean(), nullable=False, server_default=sa.false()),
        schema="identity",
    )
    op.execute("UPDATE identity.users SET full_name = display_name, is_founder = (user_type = 'founder')")
