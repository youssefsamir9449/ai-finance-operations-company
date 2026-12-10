"""Migration 0038 merges duplicate instances without losing a reference.

The first version of the migration moved four tables and missed three that also
name an instance. ``ops.tasks`` was the damaging one: its foreign key is
``ON DELETE SET NULL``, so a task assigned to a duplicate came back unassigned
after the upgrade instead of following its instance onto the row that was kept.
The loss happened during the migration's own ``DELETE``, so nothing later could
have repaired it.

These tests build a database at the revision before 0038, put a duplicate in it
with every kind of reference the schema allows, and upgrade. Afterwards no row
may point at an instance that no longer exists, no assignment may have been
dropped, and the unique index must be in place.
"""
from __future__ import annotations

import importlib.util
import pathlib
import uuid

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from app.core.config import settings
from app.core.database import get_admin_engine
from tests.conftest import _psql, _SOCKET

API_ROOT = pathlib.Path(__file__).resolve().parent.parent
BEFORE = "0037_rls_coverage"


def _migration():
    path = API_ROOT / "migrations" / "versions" / "0038_agent_instance_tenant.py"
    spec = importlib.util.spec_from_file_location("migration_0038", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _upgrade(target: str) -> None:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "migrations"))
    command.upgrade(config, target)


@pytest.fixture()
def scratch_database(monkeypatch):
    """An empty database of its own, migrated by the same Alembic chain."""
    name = f"acos_merge_{uuid.uuid4().hex[:10]}"
    _psql(f"DROP DATABASE IF EXISTS {name};")
    _psql(f"CREATE DATABASE {name} OWNER acos_owner;")
    owner_dsn = f"postgresql+psycopg2://acos_owner@/{name}?host={_SOCKET}"
    root_dsn = f"postgresql+psycopg2://postgres@/{name}?host={_SOCKET}"
    # The Alembic environment takes its URL from settings, so the upgrade has to
    # be pointed at this database rather than the suite's.
    monkeypatch.setattr(settings, "database_admin_url", owner_dsn)
    engines: list[Engine] = []
    try:
        yield owner_dsn, root_dsn, engines
    finally:
        for engine in engines:
            engine.dispose()
        _psql(f"DROP DATABASE IF EXISTS {name} WITH (FORCE);")


def _root(root_dsn: str, engines: list[Engine]) -> Engine:
    engine = create_engine(root_dsn, future=True)
    engines.append(engine)
    return engine


def _populate(engine: Engine) -> dict[str, uuid.UUID]:
    """One duplicate instance, and a row in every table that names an instance."""
    ids = {name: uuid.uuid4() for name in (
        "organization", "department", "role", "version", "client", "keeper", "duplicate",
        "task_on_duplicate", "task_on_keeper", "run", "usage", "cost", "session",
        "metadata", "definition", "workflow_version", "workflow_run", "step",
    )}
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO core.organizations (id, name, status) VALUES (:id, 'Merge test', 'active')"),
            {"id": ids["organization"]},
        )
        connection.execute(
            text(
                "INSERT INTO core.departments (id, organization_id, department_code, department_name, status)"
                " VALUES (:id, :org, 'MERGE', 'Merge test', 'active')"
            ),
            {"id": ids["department"], "org": ids["organization"]},
        )
        connection.execute(
            text(
                "INSERT INTO core.agent_roles (id, agent_code, agent_name, department_id, job_title, role_version)"
                " VALUES (:id, 'MRG-01', 'Merge test role', :department, 'Tester', '1.0')"
            ),
            {"id": ids["role"], "department": ids["department"]},
        )
        connection.execute(
            text(
                "INSERT INTO core.agent_versions (id, agent_role_id, version_number)"
                " VALUES (:id, :role, 1)"
            ),
            {"id": ids["version"], "role": ids["role"]},
        )
        connection.execute(
            text(
                "INSERT INTO core.clients (id, organization_id, client_code, legal_name, status)"
                " VALUES (:id, :org, 'MRG-CL', 'Merge test client', 'active')"
            ),
            {"id": ids["client"], "org": ids["organization"]},
        )
        # Two rows in one group, as the defect produced them: same role, tenant
        # and name. The earlier one is the keeper the merge keeps.
        for name, created in (("keeper", "2026-01-01T00:00:00Z"), ("duplicate", "2026-01-02T00:00:00Z")):
            connection.execute(
                text(
                    "INSERT INTO core.agent_instances"
                    " (id, agent_role_id, client_id, instance_name, status, created_at, updated_at)"
                    " VALUES (:id, :role, :client, 'MRG-01 runtime', 'active', :created, :created)"
                ),
                {"id": ids[name], "role": ids["role"], "client": ids["client"], "created": created},
            )
        for code, name, instance in (
            ("MRG-T1", "task_on_duplicate", ids["duplicate"]),
            ("MRG-T2", "task_on_keeper", ids["keeper"]),
        ):
            connection.execute(
                text(
                    "INSERT INTO ops.tasks (id, client_id, task_code, task_type, title, priority, status,"
                    " record_version, attempt_count, assigned_agent_instance_id)"
                    " VALUES (:id, :client, :code, 'bank_reconciliation', 'Merge test task', 'P3', 'assigned', 1, 0, :instance)"
                ),
                {"id": ids[name], "client": ids["client"], "code": code, "instance": instance},
            )
        connection.execute(
            text(
                "INSERT INTO ops.agent_runs (id, agent_instance_id, agent_version_id, agent_role_id, task_id,"
                " client_id, model_name, execution_status)"
                " VALUES (:id, :instance, :version, :role, :task, :client, 'scripted-model', 'completed')"
            ),
            {
                "id": ids["run"], "instance": ids["duplicate"], "version": ids["version"],
                "role": ids["role"], "task": ids["task_on_duplicate"], "client": ids["client"],
            },
        )
        connection.execute(
            text(
                "INSERT INTO monitoring.usage_records (id, client_id, agent_instance_id, agent_run_id)"
                " VALUES (:id, :client, :instance, :run)"
            ),
            {"id": ids["usage"], "client": ids["client"], "instance": ids["duplicate"], "run": ids["run"]},
        )
        connection.execute(
            text(
                "INSERT INTO monitoring.cost_records (id, client_id, agent_instance_id, cost_category, provider,"
                " model_name, amount, currency, usage_record_id)"
                " VALUES (:id, :client, :instance, 'model_usage', 'openai', 'scripted-model', 0.10, 'USD', :usage)"
            ),
            {"id": ids["cost"], "client": ids["client"], "instance": ids["duplicate"], "usage": ids["usage"]},
        )
        connection.execute(
            text(
                "INSERT INTO core.agent_sessions (id, client_id, agent_role_id, agent_instance_id)"
                " VALUES (:id, :client, :role, :instance)"
            ),
            {"id": ids["session"], "client": ids["client"], "role": ids["role"], "instance": ids["duplicate"]},
        )
        connection.execute(
            text(
                "INSERT INTO core.agent_session_metadata (session_id, agent_instance_id, expires_at, created_at)"
                " VALUES (:session, :instance, now(), now())"
            ),
            {"session": ids["session"], "instance": ids["duplicate"]},
        )
        connection.execute(
            text(
                "INSERT INTO ops.workflow_definitions (id, workflow_code, workflow_name, status)"
                " VALUES (:id, 'MRG-WF', 'Merge test workflow', 'active')"
            ),
            {"id": ids["definition"]},
        )
        connection.execute(
            text(
                "INSERT INTO ops.workflow_versions (id, workflow_definition_id, version_number, definition,"
                " approval_status) VALUES (:id, :definition, 1, '{}'::jsonb, 'approved')"
            ),
            {"id": ids["workflow_version"], "definition": ids["definition"]},
        )
        connection.execute(
            text(
                "INSERT INTO ops.workflow_runs (id, workflow_version_id, client_id, status, correlation_id,"
                " record_version) VALUES (:id, :version, :client, 'running', :correlation, 1)"
            ),
            {
                "id": ids["workflow_run"], "version": ids["workflow_version"],
                "client": ids["client"], "correlation": uuid.uuid4(),
            },
        )
        connection.execute(
            text(
                "INSERT INTO ops.workflow_steps (id, workflow_run_id, client_id, step_code, sequence_number,"
                " status, attempt_count, assigned_agent_instance_id)"
                " VALUES (:id, :run, :client, 'MERGE-STEP', 1, 'pending', 0, :instance)"
            ),
            {
                "id": ids["step"], "run": ids["workflow_run"], "client": ids["client"],
                "instance": ids["duplicate"],
            },
        )
    return ids


def test_the_merge_moves_every_reference_onto_the_instance_it_keeps(scratch_database):
    owner_dsn, root_dsn, engines = scratch_database
    _upgrade(BEFORE)
    engine = _root(root_dsn, engines)
    ids = _populate(engine)

    _upgrade("head")

    migration = _migration()
    with engine.connect() as connection:
        keeper = connection.execute(
            text("SELECT id FROM core.agent_instances WHERE id = :id"), {"id": ids["keeper"]}
        ).scalar_one_or_none()
        duplicate = connection.execute(
            text("SELECT id FROM core.agent_instances WHERE id = :id"), {"id": ids["duplicate"]}
        ).scalar_one_or_none()
        assert keeper == ids["keeper"]
        assert duplicate is None, "the duplicate row is merged into the keeper"

        # The regression: the task pointed at the duplicate and the foreign key
        # would have nulled the assignment when the duplicate was deleted.
        assignment = connection.execute(
            text("SELECT assigned_agent_instance_id FROM ops.tasks WHERE id = :id"),
            {"id": ids["task_on_duplicate"]},
        ).scalar_one()
        assert assignment == ids["keeper"]

        # Every other table that names an instance follows it as well.
        for schema, table, column in migration.REFERENCE_COLUMNS:
            row_id = {
                "ops.agent_runs": ids["run"],
                "ops.tasks": ids["task_on_duplicate"],
                "ops.workflow_steps": ids["step"],
                "core.agent_sessions": ids["session"],
                "monitoring.usage_records": ids["usage"],
                "monitoring.cost_records": ids["cost"],
            }.get(f"{schema}.{table}")
            if row_id is None:
                continue
            value = connection.execute(
                text(f"SELECT {column} FROM {schema}.{table} WHERE id = :id"), {"id": row_id}
            ).scalar_one()
            assert value == ids["keeper"], f"{schema}.{table}.{column} still names the merged row"

        metadata_instance = connection.execute(
            text(
                "SELECT agent_instance_id FROM core.agent_session_metadata WHERE session_id = :id"
            ),
            {"id": ids["session"]},
        ).scalar_one()
        assert metadata_instance == ids["keeper"]

        # The row that already pointed at the keeper is untouched.
        untouched = connection.execute(
            text("SELECT assigned_agent_instance_id FROM ops.tasks WHERE id = :id"),
            {"id": ids["task_on_keeper"]},
        ).scalar_one()
        assert untouched == ids["keeper"]

        index = connection.execute(
            text(
                "SELECT indexdef FROM pg_indexes"
                " WHERE schemaname = 'core' AND indexname = 'uq_agent_instance_name'"
            )
        ).scalar_one_or_none()
        assert index is not None and "NULLS NOT DISTINCT" in index


def test_the_merge_names_every_column_that_holds_an_instance_id():
    """A table added later has to be added here too, or it is merged the wrong way."""
    migration = _migration()
    covered = {(schema, table, column) for schema, table, column in migration.REFERENCE_COLUMNS}
    with get_admin_engine().connect() as connection:
        rows = connection.execute(
            text(
                "SELECT table_schema, table_name, column_name FROM information_schema.columns"
                " WHERE column_name LIKE '%agent_instance%'"
            )
        ).all()
    held = {(schema, table, column) for schema, table, column in rows}
    assert held - covered == set(), "these columns name an instance and the merge skips them"
