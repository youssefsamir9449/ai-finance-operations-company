"""TIS-001 Part 4.3 / 4.4 / 4.5 conformance for the Milestone 1-3 tables.

Renames the columns the document names differently, adds the columns it lists
and the tables Milestone 3 needs (``client_users``), plus the auth session and
idempotency stores TIS-001 Part 6.3 and Part 7.4 require.

Nothing here invents business data: new columns start NULL and the seeder only
fills what the source documents state.

Revision ID: 0003_tis001_conformance
Revises: 0002_rls_grants
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003_tis001_conformance"
down_revision = "0002_rls_grants"
branch_labels = None
depends_on = None

RUNTIME_ROLE = "acos_app"

TENANT_PREDICATE = (
    "coalesce(current_setting('app.corporate_scope', true), 'off') = 'on' "
    "OR tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid"
)


def _rename(table: str, old: str, new: str) -> None:
    op.alter_column(table, old, new_column_name=new)


def upgrade() -> None:
    # ---------------------------------------------------------------- renames
    _rename("departments", "code", "department_code")
    _rename("departments", "name", "department_name")

    _rename("agent_roles", "code", "agent_code")
    _rename("agent_roles", "name", "agent_name")
    _rename("agent_roles", "reports_to_role_id", "manager_role_id")

    _rename("clients", "code", "client_code")
    _rename("clients", "display_name", "organization_name")
    _rename("clients", "country", "country_code")
    _rename("clients", "base_currency", "reporting_currency")

    _rename("client_entities", "country", "country_code")

    _rename("engagements", "service_package_id", "package_id")
    _rename("engagements", "starts_on", "start_date")
    _rename("engagements", "ends_on", "end_date")

    _rename("agent_instances", "tenant_id", "client_id")
    _rename("agent_instances", "name", "instance_name")

    _rename("approval_requests", "fingerprint", "payload_hash")

    # ------------------------------------------------- organizations (4.3 A)
    op.add_column("organizations", sa.Column("base_currency", sa.String(3)))
    op.add_column("organizations", sa.Column("timezone", sa.String(64)))

    # --------------------------------------------------------- clients (4.3 C)
    op.add_column("clients", sa.Column("preferred_language", sa.String(32)))
    op.add_column("clients", sa.Column("timezone", sa.String(64)))

    op.add_column("client_entities", sa.Column("reporting_framework", sa.String(64)))
    op.add_column("client_entities", sa.Column("fiscal_year_end", sa.Date()))
    op.add_column(
        "client_entities",
        sa.Column("status", sa.String(32), nullable=False, server_default="active"),
    )

    # ----------------------------------------------------- engagements (4.3 C)
    op.add_column("engagements", sa.Column("engagement_code", sa.String(32)))
    op.add_column("engagements", sa.Column("contract_id", postgresql.UUID(as_uuid=True)))
    op.create_unique_constraint("uq_engagement_client_id_id", "engagements", ["client_id", "id"])
    op.create_unique_constraint("uq_engagement_code", "engagements", ["engagement_code"])
    op.create_unique_constraint("uq_contract_client_id_id", "contracts", ["client_id", "id"])
    # Tenant-safe composite keys (TIS-001 Part 4.5): a child row cannot point at
    # another client's engagement or contract.
    op.create_foreign_key(
        "fk_engagement_contract_same_client",
        "engagements",
        "contracts",
        ["client_id", "contract_id"],
        ["client_id", "id"],
        ondelete="SET NULL",
    )

    op.add_column("service_scopes", sa.Column("service_code", sa.String(64)))
    op.add_column("service_scopes", sa.Column("transaction_limit", sa.Integer()))
    op.add_column("service_scopes", sa.Column("bank_account_limit", sa.Integer()))
    op.add_column("service_scopes", sa.Column("delivery_frequency", sa.String(64)))
    op.add_column("service_scopes", sa.Column("sla_configuration", postgresql.JSONB()))
    op.alter_column("service_scopes", "scope_description", nullable=True)
    op.drop_constraint("service_scopes_engagement_id_fkey", "service_scopes", type_="foreignkey")
    op.create_foreign_key(
        "fk_service_scope_engagement_same_client",
        "service_scopes",
        "engagements",
        ["client_id", "engagement_id"],
        ["client_id", "id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_service_scopes_engagement_id", "service_scopes", ["engagement_id"])

    # --------------------------------------------------- agent roles (4.3 B)
    op.add_column("agent_roles", sa.Column("position_id", postgresql.UUID(as_uuid=True)))
    op.create_foreign_key(
        "fk_agent_roles_position", "agent_roles", "positions", ["position_id"], ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_agent_roles_position_id", "agent_roles", ["position_id"])
    # ACOS-001 Part 4.1 pairs every logical role with its position; positions and
    # roles share the document's code, so the link is a straight match.
    op.execute(
        "UPDATE agent_roles SET position_id = positions.id "
        "FROM positions WHERE positions.code = agent_roles.agent_code"
    )

    # agent_versions -> the columns TIS-001 Part 4.3 B lists
    op.add_column("agent_versions", sa.Column("version_number", sa.Integer()))
    op.add_column("agent_versions", sa.Column("system_prompt", sa.Text()))
    op.add_column("agent_versions", sa.Column("input_schema", postgresql.JSONB()))
    op.add_column("agent_versions", sa.Column("output_schema", postgresql.JSONB()))
    op.add_column("agent_versions", sa.Column("configuration", postgresql.JSONB()))
    op.add_column(
        "agent_versions",
        sa.Column("approval_status", sa.String(32), nullable=False, server_default="draft"),
    )
    op.add_column("agent_versions", sa.Column("approved_at", sa.DateTime(timezone=True)))
    op.execute(
        "UPDATE agent_versions SET version_number = "
        "COALESCE(NULLIF(regexp_replace(version_label, '\\D', '', 'g'), ''), '1')::integer"
    )
    op.alter_column("agent_versions", "version_number", nullable=False)
    op.create_unique_constraint(
        "uq_agent_version_number", "agent_versions", ["agent_role_id", "version_number"]
    )
    for column in ("version_label", "model_profile", "is_active", "notes"):
        op.drop_column("agent_versions", column)

    op.add_column("agent_instances", sa.Column("runtime_profile", postgresql.JSONB()))
    op.create_index("ix_agent_instances_client_id", "agent_instances", ["client_id"])

    # ------------------------------- reporting relationships (4.3 A, 4.5)
    op.add_column(
        "reporting_relationships", sa.Column("subordinate_role_id", postgresql.UUID(as_uuid=True))
    )
    op.add_column(
        "reporting_relationships", sa.Column("manager_role_id", postgresql.UUID(as_uuid=True))
    )
    op.add_column("reporting_relationships", sa.Column("valid_from", sa.DateTime(timezone=True)))
    op.add_column("reporting_relationships", sa.Column("valid_until", sa.DateTime(timezone=True)))
    # Preserve the existing links: position -> role through the mapping above.
    op.execute(
        "UPDATE reporting_relationships r "
        "SET subordinate_role_id = m.sub_id, manager_role_id = m.mgr_id "
        "FROM ( "
        "  SELECT r2.id AS rel_id, sub.id AS sub_id, mgr.id AS mgr_id "
        "  FROM reporting_relationships r2 "
        "  JOIN positions p_sub ON p_sub.id = r2.subordinate_position_id "
        "  JOIN agent_roles sub ON sub.position_id = p_sub.id "
        "  LEFT JOIN positions p_mgr ON p_mgr.id = r2.manager_position_id "
        "  LEFT JOIN agent_roles mgr ON mgr.position_id = p_mgr.id "
        ") m WHERE r.id = m.rel_id"
    )
    op.execute("DELETE FROM reporting_relationships WHERE subordinate_role_id IS NULL")
    op.alter_column("reporting_relationships", "subordinate_role_id", nullable=False)
    op.create_foreign_key(
        "fk_reporting_subordinate_role",
        "reporting_relationships",
        "agent_roles",
        ["subordinate_role_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_reporting_manager_role",
        "reporting_relationships",
        "agent_roles",
        ["manager_role_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_reporting_relationships_subordinate_role_id",
        "reporting_relationships",
        ["subordinate_role_id"],
    )
    op.create_index(
        "ix_reporting_relationships_manager_role_id",
        "reporting_relationships",
        ["manager_role_id"],
    )
    # TIS-001 Part 4.3 A allows "Direct or functional" only.
    op.execute("ALTER TABLE reporting_relationships DROP CONSTRAINT IF EXISTS relationship_type")
    op.execute(
        "UPDATE reporting_relationships SET relationship_type = "
        "CASE WHEN relationship_type = 'line' THEN 'direct' ELSE 'functional' END"
    )
    op.create_check_constraint(
        "relationship_type",
        "reporting_relationships",
        "relationship_type IN ('direct', 'functional')",
    )
    op.drop_column("reporting_relationships", "subordinate_position_id")
    op.drop_column("reporting_relationships", "manager_position_id")

    # ------------------------------------------------ approvals (7.3 / 4.3 G)
    op.add_column("approval_requests", sa.Column("expires_at", sa.DateTime(timezone=True)))
    op.add_column(
        "approval_decisions", sa.Column("tenant_id", postgresql.UUID(as_uuid=True))
    )
    op.create_foreign_key(
        "fk_approval_decisions_tenant",
        "approval_decisions",
        "clients",
        ["tenant_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.execute(
        "UPDATE approval_decisions SET tenant_id = approval_requests.tenant_id "
        "FROM approval_requests WHERE approval_requests.id = approval_decisions.approval_request_id"
    )
    op.create_index("ix_approval_decisions_tenant_id", "approval_decisions", ["tenant_id"])
    op.create_index("ix_approval_requests_status", "approval_requests", ["status"])
    op.create_index("ix_clients_created_at", "clients", ["created_at"])
    op.create_index("ix_agent_roles_created_at", "agent_roles", ["created_at"])
    op.create_index(
        "ix_client_accounting_configurations_external_entity_reference",
        "client_accounting_configurations",
        ["external_entity_reference"],
    )

    # ------------------------------------------- new tables (4.3 H, 6.3, 7.4)
    op.create_table(
        "client_users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("client_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(48), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["clients.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("client_id", "user_id", name="uq_client_user"),
    )
    op.create_index("ix_client_users_client_id", "client_users", ["client_id"])
    op.create_index("ix_client_users_user_id", "client_users", ["user_id"])
    op.create_index("ix_client_users_tenant_id", "client_users", ["tenant_id"])

    op.create_table(
        "user_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True)),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_id", sa.String(64), nullable=False, unique=True),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_reason", sa.String(200)),
        sa.Column("ip_address", sa.String(64)),
        sa.Column("user_agent", sa.String(400)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["clients.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])
    op.create_index("ix_user_sessions_token_id", "user_sessions", ["token_id"])
    op.create_index("ix_user_sessions_tenant_id", "user_sessions", ["tenant_id"])

    op.create_table(
        "idempotency_keys",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("key", sa.String(200), nullable=False),
        sa.Column("endpoint", sa.String(200), nullable=False),
        sa.Column("actor_id", sa.String(64), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("response_body", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("key", "endpoint", "actor_id", name="uq_idempotency_key"),
    )
    op.create_index("ix_idempotency_keys_key", "idempotency_keys", ["key"])

    # ------------------------------- row level security for the new tables
    # ``users`` is deliberately not tenant scoped: authentication happens before
    # any tenant is known, so a tenant predicate there would make login
    # impossible. Portal identities are tenant scoped through ``client_users``.
    for table in ("client_users", "user_sessions", "approval_decisions"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {table} "
            f"USING ({TENANT_PREDICATE}) WITH CHECK ({TENANT_PREDICATE})"
        )

    # Runtime privileges for the tables created after the blanket grant.
    op.execute(
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON "
        f"client_users, user_sessions, idempotency_keys, approval_decisions TO {RUNTIME_ROLE}"
    )
    # TIS-001 Part 5.3: a read-only reporting role sees data, never writes.
    op.execute(
        f"""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'acos_reporting') THEN
                GRANT USAGE ON SCHEMA public TO acos_reporting;
                GRANT SELECT ON ALL TABLES IN SCHEMA public TO acos_reporting;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'acos_integration') THEN
                GRANT USAGE ON SCHEMA public TO acos_integration;
                GRANT SELECT ON clients, client_entities, engagements, service_scopes TO acos_integration;
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    for table in ("client_users", "user_sessions", "approval_decisions"):
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("idempotency_keys")
    op.drop_table("user_sessions")
    op.drop_table("client_users")

    op.drop_index("ix_client_accounting_configurations_external_entity_reference", "client_accounting_configurations")
    op.drop_index("ix_agent_roles_created_at", "agent_roles")
    op.drop_index("ix_clients_created_at", "clients")
    op.drop_index("ix_approval_requests_status", "approval_requests")
    op.drop_index("ix_approval_decisions_tenant_id", "approval_decisions")
    op.drop_constraint("fk_approval_decisions_tenant", "approval_decisions", type_="foreignkey")
    op.drop_column("approval_decisions", "tenant_id")
    op.drop_column("approval_requests", "expires_at")

    op.add_column(
        "reporting_relationships",
        sa.Column("subordinate_position_id", postgresql.UUID(as_uuid=True)),
    )
    op.add_column(
        "reporting_relationships",
        sa.Column("manager_position_id", postgresql.UUID(as_uuid=True)),
    )
    op.execute("ALTER TABLE reporting_relationships DROP CONSTRAINT IF EXISTS relationship_type")
    op.execute(
        "UPDATE reporting_relationships SET relationship_type = "
        "CASE WHEN relationship_type = 'direct' THEN 'line' ELSE 'coordination' END"
    )
    for name in (
        "ix_reporting_relationships_manager_role_id",
        "ix_reporting_relationships_subordinate_role_id",
    ):
        op.drop_index(name, "reporting_relationships")
    for name in ("fk_reporting_manager_role", "fk_reporting_subordinate_role"):
        op.drop_constraint(name, "reporting_relationships", type_="foreignkey")
    for column in ("valid_until", "valid_from", "manager_role_id", "subordinate_role_id"):
        op.drop_column("reporting_relationships", column)

    op.drop_index("ix_agent_instances_client_id", "agent_instances")
    op.drop_column("agent_instances", "runtime_profile")
    op.add_column("agent_versions", sa.Column("version_label", sa.String(32)))
    op.add_column("agent_versions", sa.Column("model_profile", sa.String(200)))
    op.add_column("agent_versions", sa.Column("is_active", sa.Boolean(), server_default=sa.false()))
    op.add_column("agent_versions", sa.Column("notes", sa.Text()))
    op.drop_constraint("uq_agent_version_number", "agent_versions", type_="unique")
    for column in (
        "approved_at",
        "approval_status",
        "configuration",
        "output_schema",
        "input_schema",
        "system_prompt",
        "version_number",
    ):
        op.drop_column("agent_versions", column)
    op.drop_index("ix_agent_roles_position_id", "agent_roles")
    op.drop_constraint("fk_agent_roles_position", "agent_roles", type_="foreignkey")
    op.drop_column("agent_roles", "position_id")

    op.drop_index("ix_service_scopes_engagement_id", "service_scopes")
    op.drop_constraint("fk_service_scope_engagement_same_client", "service_scopes", type_="foreignkey")
    op.create_foreign_key(
        "service_scopes_engagement_id_fkey",
        "service_scopes",
        "engagements",
        ["engagement_id"],
        ["id"],
        ondelete="CASCADE",
    )
    for column in (
        "sla_configuration",
        "delivery_frequency",
        "bank_account_limit",
        "transaction_limit",
        "service_code",
    ):
        op.drop_column("service_scopes", column)
    op.alter_column("service_scopes", "scope_description", nullable=False)
    op.drop_constraint("fk_engagement_contract_same_client", "engagements", type_="foreignkey")
    op.drop_constraint("uq_contract_client_id_id", "contracts", type_="unique")
    op.drop_constraint("uq_engagement_code", "engagements", type_="unique")
    op.drop_constraint("uq_engagement_client_id_id", "engagements", type_="unique")
    op.drop_column("engagements", "contract_id")
    op.drop_column("engagements", "engagement_code")
    op.drop_column("client_entities", "status")
    op.drop_column("client_entities", "fiscal_year_end")
    op.drop_column("client_entities", "reporting_framework")
    op.drop_column("clients", "timezone")
    op.drop_column("clients", "preferred_language")
    op.drop_column("organizations", "timezone")
    op.drop_column("organizations", "base_currency")

    _rename("approval_requests", "payload_hash", "fingerprint")
    _rename("agent_instances", "instance_name", "name")
    _rename("agent_instances", "client_id", "tenant_id")
    _rename("engagements", "end_date", "ends_on")
    _rename("engagements", "start_date", "starts_on")
    _rename("engagements", "package_id", "service_package_id")
    _rename("client_entities", "country_code", "country")
    _rename("clients", "reporting_currency", "base_currency")
    _rename("clients", "country_code", "country")
    _rename("clients", "organization_name", "display_name")
    _rename("clients", "client_code", "code")
    _rename("agent_roles", "manager_role_id", "reports_to_role_id")
    _rename("agent_roles", "agent_name", "name")
    _rename("agent_roles", "agent_code", "code")
    _rename("departments", "department_name", "name")
    _rename("departments", "department_code", "code")
