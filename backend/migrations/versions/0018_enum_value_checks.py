"""CHECK constraints holding every status column to its stated values.

DBI-001 states the allowed values in the column text. The columns were created
as VARCHAR, but SQLAlchemy's non-native Enum does not emit the CHECK, so an
invalid status was accepted by the database. This adds the constraint for every
enum-backed column, and the conformance test asserts it stays.
"""
from __future__ import annotations

from alembic import op

revision = "0018_enum_value_checks"
down_revision = "0017_dbi001_column_dedup"
branch_labels = None
depends_on = None

CHECKS = (
        ("core", "organizations", "status", "ck_organizations_status_values", "active,inactive,archived"),
        ("ops", "outbox_events", "status", "ck_outbox_events_status_values", "pending,published,failed"),
        ("security", "approval_policies", "approval_type", "ck_approval_policies_approval_type_values", "founder,client,external_professional"),
        ("security", "approval_policies", "authority_level", "ck_approval_policies_authority_level_values", "level_1_autonomous,level_2_controlled,level_3_human_or_client_approval,level_4_human_only"),
        ("core", "clients", "status", "ck_clients_status_values", "prospect,qualified,proposal,contract_pending,onboarding,active,suspended,offboarding,archived"),
        ("core", "departments", "status", "ck_departments_status_values", "active,inactive,archived"),
        ("public", "client_readiness_checks", "check_type", "ck_client_readiness_checks_check_type_values", "contract,onboarding,security,service_readiness"),
        ("public", "client_readiness_checks", "status", "ck_client_readiness_checks_status_values", "pending,passed,failed"),
        ("identity", "users", "status", "ck_users_status_values", "active,suspended,retired"),
        ("public", "positions", "status", "ck_positions_status_values", "active,inactive,archived"),
        ("core", "agent_roles", "role_status", "ck_agent_roles_role_status_values", "proposed,development,testing,pilot,active,suspended,retired"),
        ("identity", "client_memberships", "status", "ck_client_memberships_status_values", "active,suspended,retired"),
        ("public", "agent_permissions", "approval_type", "ck_agent_permissions_approval_type_values", "founder,client,external_professional"),
        ("ops", "approval_requests", "approval_type", "ck_approval_requests_approval_type_values", "founder,client,external_professional"),
        ("ops", "approval_requests", "status", "ck_approval_requests_status_values", "pending,approved,rejected,cancelled,expired"),
        ("ops", "approval_requests", "execution_status", "ck_approval_requests_execution_status_values", "not_started,executed,failed"),
        ("ops", "workflow_definitions", "status", "ck_workflow_definitions_status_values", "draft,active,retired"),
        ("public", "reporting_relationships", "relationship_type", "ck_reporting_relationships_relationship_type_values", "direct,functional"),
        ("core", "agent_instances", "status", "ck_agent_instances_status_values", "proposed,development,testing,pilot,active,suspended,retired"),
        ("ops", "approval_decisions", "decision", "ck_approval_decisions_decision_values", "approved,rejected"),
        ("ops", "workflow_runs", "status", "ck_workflow_runs_status_values", "pending,running,paused,completed,failed,cancelled,interrupted"),
        ("ops", "tasks", "priority", "ck_tasks_priority_values", "P1,P2,P3,P4"),
        ("ops", "tasks", "status", "ck_tasks_status_values", "pending,ready,assigned,in_progress,waiting_handoff,completed,failed,cancelled,interrupted"),
        ("ops", "task_dependencies", "dependency_type", "ck_task_dependencies_dependency_type_values", "finish_to_start"),
        ("ops", "workflow_steps", "status", "ck_workflow_steps_status_values", "pending,ready,in_progress,completed,failed,retry_scheduled,skipped,cancelled,interrupted"),
)

ADD = """
DO $mig$
DECLARE
    r record;
    allowed text;
BEGIN
    FOR r IN
        SELECT * FROM (VALUES __ROWS__) AS v(sch, tbl, col, con, vals)
    LOOP
        IF NOT EXISTS (
            SELECT 1
              FROM pg_constraint c
              JOIN pg_class t ON t.oid = c.conrelid
              JOIN pg_namespace n ON n.oid = t.relnamespace
             WHERE n.nspname = r.sch AND t.relname = r.tbl AND c.conname = r.con
        ) THEN
            SELECT string_agg(quote_literal(item), ', ') INTO allowed
              FROM unnest(string_to_array(r.vals, ',')) AS item;
            EXECUTE format(
                'ALTER TABLE %I.%I ADD CONSTRAINT %I CHECK (%I IN (%s))',
                r.sch, r.tbl, r.con, r.col, allowed
            );
        END IF;
    END LOOP;
END
$mig$;
"""

DROP = """
DO $mig$
DECLARE
    r record;
BEGIN
    FOR r IN
        SELECT * FROM (VALUES __DROPS__) AS v(sch, tbl, con)
    LOOP
        EXECUTE format('ALTER TABLE %I.%I DROP CONSTRAINT IF EXISTS %I', r.sch, r.tbl, r.con);
    END LOOP;
END
$mig$;
"""


def upgrade() -> None:
    values = ", ".join("('{}', '{}', '{}', '{}', '{}')".format(*row) for row in CHECKS)
    op.execute(ADD.replace("__ROWS__", values))


def downgrade() -> None:
    values = ", ".join("('{}', '{}', '{}')".format(*row[:3]) for row in CHECKS)
    op.execute(DROP.replace("__ROWS__", values).replace("__DROPS__", values))
