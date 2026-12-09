"""Database foundations from DBI-001: UUIDv7 keys and the department head order."""
from __future__ import annotations

import json
import pathlib
import time
import uuid

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.modules.organization.models import Department, Organization

DATA_DIR = pathlib.Path(__file__).resolve().parents[1] / "app" / "shared" / "seed" / "data"


def _uuidv7_millis(value: uuid.UUID) -> int:
    return int(str(value).replace("-", "")[:12], 16)


def test_uuidv7_function_is_available_and_time_ordered(db):
    first = db.execute(text("SELECT uuidv7()")).scalar()
    second = db.execute(text("SELECT uuidv7()")).scalar()
    assert first.version == 7
    assert second.version == 7
    assert _uuidv7_millis(second) >= _uuidv7_millis(first)
    assert abs(_uuidv7_millis(second) / 1000 - time.time()) < 300


def test_primary_keys_default_to_uuidv7_in_the_database(db):
    default = db.execute(
        text(
            "SELECT column_default FROM information_schema.columns "
            "WHERE table_schema = 'core' AND table_name = 'departments' AND column_name = 'id'"
        )
    ).scalar()
    assert default and "uuidv7" in default


def test_rows_get_a_database_generated_uuidv7(db):
    organization_id = db.execute(select(Organization.id)).scalars().first()
    department = Department(
        organization_id=organization_id,
        department_code=f"T{uuid.uuid4().hex[:5].upper()}",
        department_name="UUIDv7 probe",
    )
    db.add(department)
    db.flush()
    assert department.id is not None
    assert department.id.version == 7
    db.rollback()


def test_department_head_must_be_an_existing_agent_role(db):
    """The seed order is enforced by the foreign key, not by convention.

    Inserting a department that names a head before the agent role exists fails,
    which is why the seed inserts departments first, the 81 roles second, and
    binds the heads last.
    """
    organization_id = db.execute(select(Organization.id)).scalars().first()
    department = Department(
        organization_id=organization_id,
        department_code=f"X{uuid.uuid4().hex[:5].upper()}",
        department_name="Premature head binding",
        head_agent_code="ZZ-99",
    )
    db.add(department)
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_seed_binds_every_department_head_by_agent_code(db):
    expected = {row["code"]: row["head"] for row in json.loads((DATA_DIR / "departments.json").read_text())}
    rows = db.execute(
        text("SELECT department_code, head_agent_code FROM core.departments")
    ).all()
    actual = {code: head for code, head in rows}
    assert actual == expected
    # And the head code resolves to a real agent role.
    resolved = db.execute(
        text(
            "SELECT count(*) FROM core.departments d "
            "JOIN core.agent_roles r ON r.agent_code = d.head_agent_code"
        )
    ).scalar()
    assert resolved == len(expected)


def test_exception_events_are_append_only(admin_session):
    """DBI-001 Part 13.4: an exception record is never deleted because it was resolved."""
    engine = admin_session.get_bind()
    with engine.connect() as connection:
        transaction = connection.begin()
        connection.execute(text("SELECT set_config('app.corporate_scope', 'on', true)"))
        exception_id = connection.execute(
            text(
                "INSERT INTO ops.exceptions (id, exception_code) "
                "VALUES (uuidv7(), 'EX-APPEND') RETURNING id"
            )
        ).scalar()
        connection.execute(
            text(
                "INSERT INTO ops.exception_events (id, exception_id, event_type, previous_status, new_status) "
                "VALUES (uuidv7(), :e, 'status_changed', 'open', 'resolved')"
            ),
            {"e": exception_id},
        )
        with pytest.raises(Exception) as update_error:
            connection.execute(
                text("UPDATE ops.exception_events SET new_status = 'open' WHERE exception_id = :e"),
                {"e": exception_id},
            )
        assert "append-only" in str(update_error.value).lower()
        transaction.rollback()


def test_system_health_events_table_matches_the_document(db):
    columns = db.execute(
        text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'monitoring' AND table_name = 'system_health_events' ORDER BY ordinal_position"
        )
    ).scalars().all()
    assert list(columns) == [
        "id",
        "component",
        "severity",
        "status",
        "event_type",
        "error_code",
        "event_details",
        "started_at",
        "resolved_at",
    ]
