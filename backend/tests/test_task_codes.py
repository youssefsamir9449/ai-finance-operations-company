"""Task codes: allocated by the database, unique by construction.

Founder decision 2026-12-09. The old generator counted rows, so two concurrent
creates read the same count and produced the same code, and nothing in the schema
rejected a duplicate. These tests hold the fix: a sequence allocates the number and
a unique index refuses a duplicate even when it is written by hand.
"""
from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError


def _client(client, headers) -> str:
    suffix = uuid.uuid4().hex[:6]
    created = client.post(
        "/api/v1/clients",
        headers=headers,
        json={
            "client_code": f"TSK-{suffix}",
            "legal_name": f"Task Client {suffix}",
            "data_classification": "synthetic",
        },
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def _create(client, headers, client_id):
    return client.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "client_id": client_id,
            "task_type": "classification",
            "title": "a task",
        },
    )


def test_codes_come_from_a_sequence_and_never_repeat(client, founder_headers):
    client_id = _client(client, founder_headers)
    codes = []
    for _ in range(5):
        created = _create(client, founder_headers, client_id)
        assert created.status_code == 201, created.text
        codes.append(created.json()["task_code"])
    assert len(set(codes)) == len(codes)


def test_concurrent_creates_cannot_receive_the_same_code(client, founder_headers):
    """The defect this closes: two creates reading the same row count."""
    client_id = _client(client, founder_headers)

    def create(_):
        return _create(client, founder_headers, client_id)

    with ThreadPoolExecutor(max_workers=6) as pool:
        responses = list(pool.map(create, range(6)))

    codes = [r.json()["task_code"] for r in responses if r.status_code == 201]
    assert len(codes) == 6, [r.text for r in responses]
    assert len(set(codes)) == 6


def test_the_database_refuses_a_duplicate_code_written_by_hand(admin_session):
    """The index is the guarantee, not the generator."""
    from app.core.database import apply_scope

    apply_scope(admin_session, None, True)
    existing = admin_session.execute(text("SELECT task_code FROM ops.tasks LIMIT 1")).scalar()
    if existing is None:
        pytest.skip("no task rows in this database")
    with pytest.raises(IntegrityError):
        admin_session.execute(
            text(
                "INSERT INTO ops.tasks (id, task_code, task_type, title, priority, status) "
                "VALUES (uuidv7(), :code, 'classification', 'duplicate', 'P3', 'pending')"
            ),
            {"code": existing},
        )
        admin_session.flush()
    admin_session.rollback()


def test_two_runs_of_one_workflow_do_not_share_a_code(db):
    """A workflow step's code is per step, not per run.

    The engine named a task after its workflow and step, so a second run of the
    same workflow asked for a code that already existed. Nothing surfaced it until
    the database refused the duplicate.
    """
    from app.core.database import apply_scope, utcnow
    from app.modules.tasks.models import Task
    from app.modules.workflows.models import WorkflowDefinition, WorkflowVersion
    from app.workflow_engine import engine as wf_engine

    code = f"WF{uuid.uuid4().hex[:8].upper()}"
    definition = WorkflowDefinition(workflow_code=code, workflow_name="Repeat runs")
    db.add(definition)
    db.flush()
    version = WorkflowVersion(
        workflow_definition_id=definition.id,
        version_number=1,
        definition={"workflow_code": code, "steps": [{"code": "A", "title": "Collect data",
                                                      "task_type": "generic"}]},
        approved_at=utcnow(),
    )
    db.add(version)
    db.flush()

    codes = []
    for _ in range(2):
        run = wf_engine.start_run(db, version=version, client_id=None)
        db.commit()
        apply_scope(db, None, True)
        tasks = list(
            db.execute(select(Task).where(Task.workflow_run_id == run.id)).scalars()
        )
        assert len(tasks) == 1
        codes.append(tasks[0].task_code)

    assert len(set(codes)) == 2, codes


def test_the_permission_catalogue_key_is_unique_in_the_database(admin_session):
    """DBI-001 states permission_code UNIQUE; the model said so and the database did not."""
    from app.core.database import apply_scope

    apply_scope(admin_session, None, True)
    existing = admin_session.execute(
        text("SELECT permission_code FROM security.permission_catalog LIMIT 1")
    ).scalar()
    assert existing, "the permission catalogue should be seeded"
    with pytest.raises(IntegrityError):
        admin_session.execute(
            text(
                "INSERT INTO security.permission_catalog "
                "(id, permission_code, resource, action) "
                "VALUES (uuidv7(), :code, 'clients', 'read')"
            ),
            {"code": existing},
        )
        admin_session.flush()
    admin_session.rollback()


def test_a_package_code_is_unique_and_may_still_be_empty(admin_session):
    """The blueprint states no package codes, so an empty code must stay legal."""
    from app.core.database import apply_scope

    apply_scope(admin_session, None, True)
    admin_session.execute(
        text(
            "INSERT INTO core.service_packages (id, package_code, package_name, status) "
            "VALUES (uuidv7(), NULL, 'Unstated package A', 'draft'), "
            "(uuidv7(), NULL, 'Unstated package B', 'draft')"
        )
    )
    admin_session.execute(
        text(
            "INSERT INTO core.service_packages (id, package_code, package_name, status) "
            "VALUES (uuidv7(), 'PKG-DUPLICATE', 'Stated package', 'draft')"
        )
    )
    admin_session.flush()
    with pytest.raises(IntegrityError):
        admin_session.execute(
            text(
                "INSERT INTO core.service_packages (id, package_code, package_name, status) "
                "VALUES (uuidv7(), 'PKG-DUPLICATE', 'Second package', 'draft')"
            )
        )
        admin_session.flush()
    admin_session.rollback()
