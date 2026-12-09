"""Session retention: thirty days of content, twelve months of metadata.

Founder decision 2026-12-09, Part 11.6. These tests hold the policy to what it
says: content is deleted and not archived, the metadata that survives carries no
transcript text, tool names survive their arguments and results, and a purge is
idempotent.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select, text

from app.core.database import apply_scope
from app.modules.sessions import retention
from app.modules.sessions.models import AgentSessionMetadata


def _open(client, headers, client_id=None):
    role = client.get("/api/v1/agents?q=FO-05", headers=headers).json()[0]
    body = {"agent_role_id": role["id"]}
    if client_id is not None:
        body["client_id"] = str(client_id)
    created = client.post("/api/v1/agent-sessions", headers=headers, json=body)
    assert created.status_code == 201, created.text
    return created.json()["id"]


def _turn(client, headers, session_id, speaker, content, **extra):
    payload = {"speaker": speaker, "content": content}
    payload.update(extra)
    created = client.post(f"/api/v1/agent-sessions/{session_id}/turns", headers=headers, json=payload)
    assert created.status_code == 201, created.text
    return created.json()


def _backdate(admin_session, session_id, days):
    # The admin session's tenant setting is transaction-local, so it is re-applied
    # after every commit; without it row level security hides the row.
    apply_scope(admin_session, None, True)
    admin_session.execute(
        text("UPDATE core.agent_sessions SET opened_at = :when WHERE id = :id"),
        {"when": datetime.now(timezone.utc) - timedelta(days=days), "id": session_id},
    )
    admin_session.commit()


def test_content_past_thirty_days_is_deleted_and_the_session_stays(
    client, founder_headers, admin_session
):
    session_id = _open(client, founder_headers)
    _turn(client, founder_headers, session_id, "user", "which invoices are unmatched?")
    _turn(client, founder_headers, session_id, "agent", "three, all under 5,000 EGP")
    _backdate(admin_session, session_id, 31)

    run = client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)
    assert run.status_code == 200, run.text
    # The suite shares one database, so this asserts about its own session rather
    # than about a total that other tests can change.
    assert run.json()["sessions_purged"] >= 1
    assert run.json()["turns_deleted"] >= 2

    detail = client.get(f"/api/v1/agent-sessions/{session_id}", headers=founder_headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["turns"] == []
    assert detail.json()["content_purged_at"] is not None


def test_content_inside_thirty_days_is_untouched(client, founder_headers, admin_session):
    session_id = _open(client, founder_headers)
    _turn(client, founder_headers, session_id, "user", "still inside the window")
    _backdate(admin_session, session_id, 12)

    client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)

    detail = client.get(f"/api/v1/agent-sessions/{session_id}", headers=founder_headers)
    assert len(detail.json()["turns"]) == 1
    assert detail.json()["turns"][0]["content"] == "still inside the window"
    assert detail.json()["content_purged_at"] is None


def test_the_metadata_keeps_tool_names_and_no_transcript_text(
    client, founder_headers, admin_session
):
    session_id = _open(client, founder_headers)
    _turn(
        client, founder_headers, session_id, "tool", "raw payload that must not survive",
        tool_name="get_transactions", outcome_summary="42 rows", error_code=None,
    )
    _backdate(admin_session, session_id, 45)
    client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)

    apply_scope(admin_session, None, True)
    row = admin_session.execute(
        select(AgentSessionMetadata).where(AgentSessionMetadata.session_id == session_id)
    ).scalar_one()
    assert row.tool_calls == [{"tool": "get_transactions", "outcome": "42 rows"}]
    assert row.content_purged_at is not None
    assert row.expires_at > datetime.now(timezone.utc) + timedelta(days=300)
    # Nothing in the row can hold the content that was deleted.
    columns = set(AgentSessionMetadata.__table__.columns.keys())
    assert not {"content", "transcript", "summary", "arguments", "result"} & columns


def test_a_second_purge_does_nothing(client, founder_headers, admin_session):
    session_id = _open(client, founder_headers)
    _turn(client, founder_headers, session_id, "user", "one turn")
    _backdate(admin_session, session_id, 40)
    client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)
    purged_at = client.get(f"/api/v1/agent-sessions/{session_id}", headers=founder_headers).json()[
        "content_purged_at"
    ]
    assert purged_at is not None

    client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)
    again = client.get(f"/api/v1/agent-sessions/{session_id}", headers=founder_headers).json()
    assert again["content_purged_at"] == purged_at
    assert again["turns"] == []


def test_metadata_expires_after_its_year(client, founder_headers, admin_session):
    session_id = _open(client, founder_headers)
    _turn(client, founder_headers, session_id, "user", "one turn")
    _backdate(admin_session, session_id, 40)
    client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)

    apply_scope(admin_session, None, True)
    admin_session.execute(
        text("UPDATE core.agent_session_metadata SET expires_at = :when WHERE session_id = :id"),
        {"when": datetime.now(timezone.utc) - timedelta(days=1), "id": session_id},
    )
    admin_session.commit()

    run = client.post("/api/v1/agent-sessions/retention/expire-metadata", headers=founder_headers)
    assert run.status_code == 200, run.text
    assert run.json()["metadata_deleted"] >= 1
    apply_scope(admin_session, None, True)
    assert admin_session.execute(
        select(AgentSessionMetadata).where(AgentSessionMetadata.session_id == session_id)
    ).scalar_one_or_none() is None


def test_a_tool_outcome_is_sanitized_before_it_is_kept(client, founder_headers, admin_session):
    session_id = _open(client, founder_headers)
    _turn(
        client, founder_headers, session_id, "tool", "called the provider",
        tool_name="fetch_statement", outcome_summary="sent to a@b.co with key sk-" + "e" * 32,
    )
    _backdate(admin_session, session_id, 35)
    client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)

    apply_scope(admin_session, None, True)
    row = admin_session.execute(
        select(AgentSessionMetadata).where(AgentSessionMetadata.session_id == session_id)
    ).scalar_one()
    kept = row.tool_calls[0]["outcome"]
    assert "a@b.co" not in kept
    assert "sk-" not in kept
