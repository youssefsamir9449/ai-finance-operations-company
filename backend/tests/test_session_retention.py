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


def test_a_failed_sanitization_stores_nothing(client, founder_headers, admin_session, monkeypatch):
    """Founder decision 2026-12-09: a sanitization failure blocks the write.

    The content is not stored, the failure is recorded without the text, and a
    finished task is not a reason to make an exception.
    """
    from app.modules.sessions import router as sessions_router

    def _boom(_content, **_kwargs):
        raise RuntimeError("sanitizer unavailable")

    session_id = _open(client, founder_headers)
    monkeypatch.setattr(sessions_router, "sanitize", _boom)

    refused = client.post(
        f"/api/v1/agent-sessions/{session_id}/turns",
        headers=founder_headers,
        json={"speaker": "user", "content": "password: hunter2"},
    )
    assert refused.status_code == 422, refused.text
    assert "not stored" in refused.json()["error"]["message"]

    monkeypatch.undo()
    detail = client.get(f"/api/v1/agent-sessions/{session_id}", headers=founder_headers)
    assert detail.json()["turns"] == []

    apply_scope(admin_session, None, True)
    failure = admin_session.execute(
        text(
            "SELECT event_payload::text FROM audit.audit_events "
            "WHERE event_type = 'agent_session_turn.redaction_failed' ORDER BY occurred_at DESC LIMIT 1"
        )
    ).scalar_one()
    assert "hunter2" not in failure


def test_purging_one_clients_session_leaves_another_clients_alone(
    client, founder_headers, two_clients, admin_session
):
    """Session isolation, on the retention path as well as the read path."""
    mine = _open(client, founder_headers, two_clients["a"])
    theirs = _open(client, founder_headers, two_clients["b"])
    _turn(client, founder_headers, mine, "user", "client A content")
    _turn(client, founder_headers, theirs, "user", "client B content")
    _backdate(admin_session, mine, 40)
    _backdate(admin_session, theirs, 40)

    client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)
    for session_id in (mine, theirs):
        detail = client.get(f"/api/v1/agent-sessions/{session_id}", headers=founder_headers)
        assert detail.status_code == 200
        assert detail.json()["turns"] == []
    apply_scope(admin_session, None, True)
    rows = admin_session.execute(
        text("SELECT session_id FROM core.agent_session_metadata WHERE session_id IN (:a, :b)"),
        {"a": mine, "b": theirs},
    ).all()
    assert len(rows) == 2


def test_the_purged_content_is_nowhere_else_in_the_database(
    client, founder_headers, admin_session
):
    """No cold archive: after the purge the marker is in no table that holds text."""
    marker = "MARKER-7f3c1d-needle"
    session_id = _open(client, founder_headers)
    _turn(client, founder_headers, session_id, "tool", f"payload {marker}", tool_name="fetch")
    _backdate(admin_session, session_id, 40)
    client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)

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


def test_purging_a_session_leaves_the_financial_records_alone(
    client, founder_headers, two_clients, admin_session
):
    """Part 11.6 keeps session retention and business-record retention apart.

    A session is not the ledger. Deleting its content must not touch the prepared
    transaction or the client it belonged to.
    """
    client_id = two_clients["a"]
    draft = client.post(
        f"/api/v1/clients/{client_id}/transaction-drafts",
        headers=founder_headers,
        json={
            "transaction_type": "bank_fee",
            "transaction_date": "2026-11-30",
            "reference_number": "RET-1",
            "description": "bank charges",
            "amount": "1250.7500",
            "currency": "EGP",
        },
    )
    assert draft.status_code == 201, draft.text

    session_id = _open(client, founder_headers, client_id)
    _turn(client, founder_headers, session_id, "tool", "read the statement", tool_name="get_bank_transactions")
    _backdate(admin_session, session_id, 40)
    client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)

    still_there = client.get(f"/api/v1/transaction-drafts/{draft.json()['id']}", headers=founder_headers)
    assert still_there.status_code == 200, still_there.text
    assert still_there.json()["amount"] == "1250.7500"

    the_client = client.get(f"/api/v1/clients/{client_id}", headers=founder_headers)
    assert the_client.status_code == 200, the_client.text


def _document_client(client, headers) -> str:
    import uuid as _uuid

    suffix = _uuid.uuid4().hex[:6]
    created = client.post(
        "/api/v1/clients",
        headers=headers,
        json={
            "client_code": f"RET-{suffix}",
            "legal_name": f"Retention Client {suffix}",
            "data_classification": "synthetic",
        },
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def test_purging_a_session_leaves_its_documents_and_extractions_intact(
    client, founder_headers, admin_session, monkeypatch
):
    """Test 8 of the nine, the document-linked half.

    A session that worked on a document is purged after thirty days. The
    document, its version, its stored bytes and its queued extraction all
    survive, because session retention reaches only session content.
    """
    from app.modules.documents import scanning

    monkeypatch.setattr(
        scanning,
        "configured_scanner",
        lambda: (lambda content: scanning.ScanResult(verdict="clean", engine="stand-in")),
    )
    pdf = b"%PDF-1.4\nsynthetic statement for the retention test\n%%EOF\n"
    client_id = _document_client(client, founder_headers)

    started = client.post(
        "/api/v1/documents/upload",
        headers=founder_headers,
        json={
            "client_id": client_id,
            "file_name": "statement.pdf",
            "mime_type": "application/pdf",
            "file_size": len(pdf),
            "document_type": "bank_statement",
            "classification": "financial",
        },
    )
    assert started.status_code == 201, started.text
    document_id = started.json()["document"]["id"]
    stored = client.put(started.json()["upload"]["url"], content=pdf)
    assert stored.status_code == 200, stored.text
    scanned = client.post(f"/api/v1/documents/{document_id}/scan", headers=founder_headers)
    assert scanned.status_code == 200, scanned.text
    extracted = client.post(f"/api/v1/documents/{document_id}/extract", headers=founder_headers)
    assert extracted.status_code == 201, extracted.text
    extraction_id = extracted.json()["id"]

    session_id = _open(client, founder_headers, client_id)
    _turn(client, founder_headers, session_id, "user", "read statement.pdf and list the fees")
    _turn(client, founder_headers, session_id, "agent", "two fees, 1,250.7500 EGP in total")
    _backdate(admin_session, session_id, 31)

    run = client.post("/api/v1/agent-sessions/retention/purge", headers=founder_headers)
    assert run.status_code == 200, run.text

    # The session's content is gone.
    detail = client.get(f"/api/v1/agent-sessions/{session_id}", headers=founder_headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["turns"] == []
    assert detail.json()["content_purged_at"] is not None

    # The document, its version, its bytes and its extraction are untouched.
    document = client.get(f"/api/v1/documents/{document_id}", headers=founder_headers)
    assert document.status_code == 200, document.text
    assert document.json()["processing_status"] == "extraction_requested"
    versions = client.get(f"/api/v1/documents/{document_id}/versions", headers=founder_headers)
    assert versions.status_code == 200, versions.text
    assert [row["version_number"] for row in versions.json()] == [1]
    extractions = client.get(f"/api/v1/documents/{document_id}/extractions", headers=founder_headers)
    assert extractions.status_code == 200, extractions.text
    assert [row["id"] for row in extractions.json()] == [extraction_id]

    ticket = client.post(
        f"/api/v1/documents/{document_id}/download-url", headers=founder_headers
    )
    assert ticket.status_code == 200, ticket.text
    content = client.get(ticket.json()["url"])
    assert content.status_code == 200, content.text
    assert content._response.content == pdf
