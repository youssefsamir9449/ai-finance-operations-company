"""audit.audit_events as DBI-001 Part 15.1 states it.

The gap migration already added event_payload, occurred_at, scope_type,
client_id and correlation_id as empty columns. This one fills them from the old
columns, replaces the two actor columns with the document's actor_type/actor_id
pair, drops payload, created_at, updated_at and the old actor columns, and makes
the table append-only for the runtime role, which the document requires.
"""
from __future__ import annotations

from alembic import op

revision = "0013_dbi001_audit_events"
down_revision = "0012_dbi001_identity_users"
branch_labels = None
depends_on = None

APPEND_ONLY = """
CREATE OR REPLACE FUNCTION audit.audit_events_append_only() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'audit.audit_events is append-only: % is not allowed', TG_OP;
END;
$$;

CREATE TRIGGER audit_events_append_only
BEFORE UPDATE OR DELETE ON audit.audit_events
FOR EACH ROW EXECUTE FUNCTION audit.audit_events_append_only();
"""


def upgrade() -> None:
    op.execute("UPDATE audit.audit_events SET event_payload = payload WHERE event_payload IS NULL")
    op.execute("UPDATE audit.audit_events SET occurred_at = created_at WHERE occurred_at IS NULL")
    op.execute(
        """
        UPDATE audit.audit_events
        SET actor_type = CASE WHEN actor_agent_role_id IS NOT NULL THEN 'agent_role' ELSE 'user' END,
            actor_id = COALESCE(actor_agent_role_id, actor_user_id)
        WHERE actor_id IS NULL
        """
    )
    op.execute(
        "UPDATE audit.audit_events SET client_id = tenant_id, "
        "scope_type = CASE WHEN tenant_id IS NULL THEN 'organization' ELSE 'client' END "
        "WHERE scope_type IS NULL"
    )
    op.execute("ALTER TABLE audit.audit_events ALTER COLUMN occurred_at SET NOT NULL")
    op.execute("ALTER TABLE audit.audit_events ALTER COLUMN actor_type SET NOT NULL")
    for column in ("payload", "actor_user_id", "actor_agent_role_id", "created_at", "updated_at"):
        op.drop_column("audit_events", column, schema="audit")
    op.execute(APPEND_ONLY)
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'acos_app') THEN
                EXECUTE 'REVOKE UPDATE, DELETE ON audit.audit_events FROM acos_app';
                EXECUTE 'GRANT SELECT, INSERT ON audit.audit_events TO acos_app';
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS audit_events_append_only ON audit.audit_events")
    op.execute("DROP FUNCTION IF EXISTS audit.audit_events_append_only()")
