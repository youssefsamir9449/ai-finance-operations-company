"""Agent sessions as a first-class record (TIS-001 Part 11.5).

Part 11.5 lets a session hold multi-turn context and says plainly what it is not:
tasks, workflow status, client accounting policies, approval decisions, financial
transactions and audit evidence. These tests check the record works, that it is
tenant-scoped, and that it cannot drift into being the place a decision lives.
"""
from __future__ import annotations

import uuid

from sqlalchemy import text


def _role(client, headers, code="FO-05"):
    roles = client.get(f"/api/v1/agents?q={code}", headers=headers).json()
    return roles[0]


def _open(client, headers, client_id=None, role=None):
    role = role or _role(client, headers)
    body = {"agent_role_id": role["id"]}
    if client_id is not None:
        body["client_id"] = str(client_id)
    response = client.post("/api/v1/agent-sessions", headers=headers, json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_a_session_holds_turns_in_order(client, founder_headers):
    session = _open(client, founder_headers)
    assert session["status"] == "open"
    assert session["turn_count"] == 0
    assert session["closed_at"] is None

    first = client.post(
        f"/api/v1/agent-sessions/{session['id']}/turns",
        headers=founder_headers,
        json={"speaker": "user", "content": "which invoices are still unmatched?"},
    )
    assert first.status_code == 201, first.text
    second = client.post(
        f"/api/v1/agent-sessions/{session['id']}/turns",
        headers=founder_headers,
        json={"speaker": "agent", "content": "three, all under 5,000 EGP"},
    )
    assert second.status_code == 201, second.text

    detail = client.get(f"/api/v1/agent-sessions/{session['id']}", headers=founder_headers)
    assert detail.status_code == 200, detail.text
    body = detail.json()
    assert [turn["sequence"] for turn in body["turns"]] == [1, 2]
    assert [turn["speaker"] for turn in body["turns"]] == ["user", "agent"]
    assert body["turn_count"] == 2


def test_a_closed_session_takes_no_more_turns(client, founder_headers):
    session = _open(client, founder_headers)
    closed = client.post(f"/api/v1/agent-sessions/{session['id']}/close", headers=founder_headers)
    assert closed.status_code == 200, closed.text
    assert closed.json()["status"] == "closed"
    assert closed.json()["closed_at"] is not None

    refused = client.post(
        f"/api/v1/agent-sessions/{session['id']}/turns",
        headers=founder_headers,
        json={"speaker": "user", "content": "one more thing"},
    )
    assert refused.status_code == 409, refused.text

    again = client.post(f"/api/v1/agent-sessions/{session['id']}/close", headers=founder_headers)
    assert again.status_code == 409, again.text


def test_a_portal_identity_cannot_touch_agent_sessions(client, founder_headers, client_user, two_clients):
    """A client identity holds no agent permission, so the refusal comes first.

    Permission is checked before tenancy: a portal user is refused with
    PERMISSION_DENIED rather than a 404, because they never reach the row. The
    tenant 404 and row level security are covered by the database test below.
    """
    session = _open(client, founder_headers, client_id=two_clients["b"])
    read = client.get(f"/api/v1/agent-sessions/{session['id']}", headers=client_user["headers"])
    assert read.status_code == 403, read.text
    assert read.json()["error"]["code"] == "PERMISSION_DENIED"
    wrote = client.post(
        f"/api/v1/agent-sessions/{session['id']}/turns",
        headers=client_user["headers"],
        json={"speaker": "user", "content": "hello"},
    )
    assert wrote.status_code == 403, wrote.text
    listed = client.get("/api/v1/agent-sessions", headers=client_user["headers"])
    assert listed.status_code == 403, listed.text


def test_a_version_from_another_role_is_refused(client, founder_headers):
    role = _role(client, founder_headers)
    other = _role(client, founder_headers, "FO-06")
    versions = client.get(f"/api/v1/agents/{other['id']}/versions", headers=founder_headers).json()
    mismatched = client.post(
        "/api/v1/agent-sessions",
        headers=founder_headers,
        json={"agent_role_id": role["id"], "agent_version_id": versions[0]["id"]},
    )
    assert mismatched.status_code == 422, mismatched.text


def test_the_session_tables_cannot_hold_a_decision(db):
    """Part 11.5's exclusion list, enforced by the shape of the record.

    A session that grew a task status, an approval outcome or an amount would
    become the place a decision lives, which Part 11.5 rules out.
    """
    forbidden = {
        "task_status",
        "approval_decision",
        "approved",
        "amount",
        "currency",
        "transaction_id",
        "journal_entry_id",
        "accounting_policy",
        "audit_evidence",
    }
    for table in ("agent_sessions", "agent_session_turns"):
        columns = {
            row[0]
            for row in db.execute(
                text(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_schema = 'core' AND table_name = :t"
                ),
                {"t": table},
            )
        }
        assert columns, f"{table} has no columns; the migration did not run"
        assert columns.isdisjoint(forbidden), f"{table} carries {columns & forbidden}"


def test_a_session_row_is_tenant_scoped_in_the_database(client, founder_headers, db, two_clients):
    """Row level security, not only the application check."""
    session = _open(client, founder_headers, client_id=two_clients["a"])
    db.execute(text("SELECT set_config('app.corporate_scope', 'off', true)"))
    db.execute(
        text("SELECT set_config('app.tenant_id', :t, true)"), {"t": str(two_clients["b"])}
    )
    visible = db.execute(text("SELECT count(*) FROM core.agent_sessions")).scalar_one()
    assert visible == 0, "a tenant could read another tenant's agent sessions"
