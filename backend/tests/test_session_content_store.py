"""Session content outside the database: a reference in the row, bytes in a store.

Founder decision 2026-12-09, Part 11.6, option (b). These tests hold the shape of
that decision and are explicit about what they do not prove: the only store that
exists is an in-memory one for tests, no object store is provisioned, and no
credential is read. What is proven here is the seam and the guarantees that hang
off it: the row carries a reference and no content, the purge deletes the object
and destroys its key in one call, the lifecycle rule destroys what outlives its
thirty days, and a turn whose content is gone says so instead of going blank.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text

from app.core.database import apply_scope
from app.modules.sessions import content_store
from app.modules.sessions.content_store import (
    ContentUnavailable,
    InMemoryContentStore,
    build_content_store,
)


@pytest.fixture()
def store(client, monkeypatch):
    """A deployment with a content store configured, and the store itself."""
    from app.core.config import settings

    monkeypatch.setattr(settings, "session_content_store", "memory", raising=False)
    content_store.reset_content_store()
    built = content_store.get_content_store()
    assert built is not None
    try:
        yield built
    finally:
        content_store.reset_content_store()


def _open(client, headers):
    role = client.get("/api/v1/agents?q=FO-05", headers=headers).json()[0]
    created = client.post(
        "/api/v1/agent-sessions", headers=headers, json={"agent_role_id": role["id"]}
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def _turn(client, headers, session_id, speaker, content):
    created = client.post(
        f"/api/v1/agent-sessions/{session_id}/turns",
        headers=headers,
        json={"speaker": speaker, "content": content},
    )
    assert created.status_code == 201, created.text
    return created.json()


def _row(admin_session, session_id):
    apply_scope(admin_session, None, True)
    return admin_session.execute(
        text(
            "SELECT content, content_ref FROM core.agent_session_turns "
            "WHERE session_id = :s ORDER BY sequence LIMIT 1"
        ),
        {"s": session_id},
    ).one()


def test_a_turn_is_written_to_the_store_and_the_row_keeps_only_a_reference(
    client, founder_headers, admin_session, store
):
    session_id = _open(client, founder_headers)
    created = _turn(client, founder_headers, session_id, "user", "bank fee 1,250.7500 EGP")

    # The caller reads the content back as text.
    assert created["content"] == "bank fee 1,250.7500 EGP"

    # The row holds a reference, and the reference is not the content.
    content, reference = _row(admin_session, session_id)
    assert content is None
    assert reference is not None and reference.startswith("store:v1:")
    assert "1,250.7500" not in reference

    # And the store holds exactly one object for it.
    assert store.object_count == 1
    assert store.get(uuid.UUID(session_id), reference) == "bank fee 1,250.7500 EGP"


def test_the_reference_row_carries_no_content_anywhere_in_the_database(
    client, founder_headers, admin_session, store
):
    """Test 2 of the nine, made stronger rather than weaker.

    While the session is still live, and before any purge, the marker that was
    written into the turn is in no text, varchar or jsonb column in the database:
    the content went to the store and only a reference came back.
    """
    marker = "MARKER-c41b9e-needle"
    session_id = _open(client, founder_headers)
    _turn(client, founder_headers, session_id, "user", f"payload {marker}")

    apply_scope(admin_session, None, True)
    tables = admin_session.execute(
        text(
            "SELECT table_schema || '.' || table_name FROM information_schema.columns "
            "WHERE table_schema IN ('core', 'finance', 'audit', 'ops') "
            "AND data_type IN ('text', 'character varying', 'jsonb') "
            "GROUP BY table_schema, table_name"
        )
    ).scalars().all()
    hits = []
    for table in tables:
        found = admin_session.execute(
            text(f"SELECT count(*) FROM {table} t WHERE cast(to_jsonb(t) AS text) LIKE :m"),
            {"m": f"%{marker}%"},
        ).scalar_one()
        if found:
            hits.append(table)
    assert hits == []


def test_the_purge_deletes_the_object_and_destroys_its_key_in_one_call(
    client, founder_headers, admin_session, store
):
    session_id = _open(client, founder_headers)
    _turn(client, founder_headers, session_id, "user", "which invoices are unmatched?")
    _turn(client, founder_headers, session_id, "agent", "three, all under 5,000 EGP")
    _, reference = _row(admin_session, session_id)
    assert store.object_count == 2

    apply_scope(admin_session, None, True)
    admin_session.execute(
        text("UPDATE core.agent_sessions SET opened_at = :when WHERE id = :id"),
        {"when": datetime.now(timezone.utc) - timedelta(days=31), "id": session_id},
    )
    admin_session.commit()

    run = client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)
    assert run.status_code == 200, run.text

    # The objects and their keys are gone, so the content is unreadable even if a
    # copy of the store's bytes existed somewhere.
    assert store.object_count == 0
    with pytest.raises(ContentUnavailable):
        store.get(uuid.UUID(session_id), reference)

    # And the audit says what happened, with the count rather than a claim.
    apply_scope(admin_session, None, True)
    payload = admin_session.execute(
        text(
            "SELECT event_payload FROM audit.audit_events WHERE entity_id = :id "
            "AND event_type = 'agent_session.content_purged'"
        ),
        {"id": str(session_id)},
    ).scalar_one()
    assert payload["objects_destroyed"] == 2
    assert payload["turns_deleted"] == 2


def test_the_lifecycle_rule_destroys_what_outlives_thirty_days(store):
    """The store has its own clock, so content does not depend on the purge job."""
    now = datetime.now(timezone.utc)
    session_id = uuid.uuid4()
    old = store.put(session_id, "old content", now=now - timedelta(days=31))
    fresh = store.put(session_id, "fresh content", now=now)

    assert store.sweep(now=now) == 1
    with pytest.raises(ContentUnavailable):
        store.get(session_id, old)
    assert store.get(session_id, fresh) == "fresh content"


def test_a_reference_from_another_session_cannot_be_read(store):
    session_id = uuid.uuid4()
    other = uuid.uuid4()
    reference = store.put(session_id, "one client's content")

    with pytest.raises(ContentUnavailable):
        store.get(other, reference)
    assert store.destroy(other, reference) is False
    assert store.get(session_id, reference) == "one client's content"


def test_a_turn_whose_object_is_gone_says_so_instead_of_going_blank(
    client, founder_headers, admin_session, store
):
    session_id = _open(client, founder_headers)
    _turn(client, founder_headers, session_id, "user", "content that will be lost")
    _, reference = _row(admin_session, session_id)
    store.destroy(uuid.UUID(session_id), reference)

    detail = client.get(f"/api/v1/agent-sessions/{session_id}", headers=founder_headers)
    assert detail.status_code == 200, detail.text
    turns = detail.json()["turns"]
    assert len(turns) == 1
    assert turns[0]["content"].startswith("[unavailable:")
    assert "content that will be lost" not in turns[0]["content"]


def test_no_store_is_the_default_and_an_unknown_one_is_refused():
    class Settings:
        session_content_store = "none"

    assert build_content_store(Settings()) is None

    class Unknown:
        session_content_store = "s3"

    with pytest.raises(ValueError):
        build_content_store(Unknown())

    from app.core.config import Settings as RealSettings

    assert RealSettings().session_content_store == "none"


def test_the_in_memory_store_is_not_durable_and_holds_nothing_new():
    """The shipped implementation is tests-only: a new instance starts empty."""
    first = InMemoryContentStore()
    session_id = uuid.uuid4()
    reference = first.put(session_id, "content")
    assert first.get(session_id, reference) == "content"

    second = InMemoryContentStore()
    assert second.object_count == 0
    with pytest.raises(ContentUnavailable):
        second.get(session_id, reference)
