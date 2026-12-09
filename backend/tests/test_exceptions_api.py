"""Exception API (TIS-001 Part 6.11).

The list and the four operations are exercised against a real Postgres; nothing
here mocks the database.
"""
from __future__ import annotations

import uuid


def _create(client, headers, **overrides) -> dict:
    payload = {
        "exception_code": f"EXC-{uuid.uuid4().hex[:6]}",
        "category": "reconciliation",
        "severity": "high",
        "description": "bank line has no matching journal entry",
        "status": "open",
    }
    payload.update(overrides)
    response = client.post("/api/v1/exceptions", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_list_and_fetch_exception(client, founder_headers):
    created = _create(client, founder_headers)
    assert created["exception_code"].startswith("EXC-")
    assert created["resolved_at"] is None

    listed = client.get("/api/v1/exceptions", headers=founder_headers)
    assert listed.status_code == 200
    assert created["id"] in {row["id"] for row in listed.json()}

    fetched = client.get(f"/api/v1/exceptions/{created['id']}", headers=founder_headers)
    assert fetched.status_code == 200
    assert fetched.json()["description"] == "bank line has no matching journal entry"


def test_exception_applies_only_the_fields_it_is_given(client, founder_headers):
    created = _create(client, founder_headers)
    # No status is sent, so none is invented.
    bare = client.post(
        "/api/v1/exceptions",
        headers=founder_headers,
        json={"exception_code": f"EXC-{uuid.uuid4().hex[:6]}"},
    )
    assert bare.status_code == 201
    assert bare.json()["status"] is None
    assert bare.json()["severity"] is None
    assert bare.json()["id"] != created["id"]


def test_assign_resolve_and_escalate(client, founder_headers):
    created = _create(client, founder_headers)
    agent_id = client.get("/api/v1/agents", headers=founder_headers).json()[0]["id"]

    assigned = client.post(
        f"/api/v1/exceptions/{created['id']}/assign",
        headers=founder_headers,
        json={"assigned_agent_role_id": agent_id},
    )
    assert assigned.status_code == 200
    assert assigned.json()["assigned_agent_role_id"] == agent_id

    escalated = client.post(
        f"/api/v1/exceptions/{created['id']}/escalate",
        headers=founder_headers,
        json={"severity": "critical", "reason": "client deadline today"},
    )
    assert escalated.status_code == 200
    assert escalated.json()["severity"] == "critical"
    assert escalated.json()["status"] == "open"

    resolved = client.post(
        f"/api/v1/exceptions/{created['id']}/resolve",
        headers=founder_headers,
        json={"resolution": "matched against the corrected journal", "status": "resolved"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"
    assert resolved.json()["resolved_at"] is not None


def test_exception_detail_hides_another_clients_exception(client, founder_headers, client_user, two_clients):
    """A client portal caller must never read another client's exception.

    Either answer is acceptable and neither discloses the row: a refusal at the
    permission layer (403) or a not-found (404) once the caller holds the
    permission but not the client.
    """
    other = _create(client, founder_headers, client_id=two_clients["b"])
    response = client.get(f"/api/v1/exceptions/{other['id']}", headers=client_user["headers"])
    assert response.status_code in (403, 404)

    listed = client.get("/api/v1/exceptions", headers=client_user["headers"])
    if listed.status_code == 200:
        assert other["id"] not in {row["id"] for row in listed.json()}
    else:
        assert listed.status_code == 403


def test_client_user_cannot_raise_an_exception_on_another_client(client, client_user, two_clients):
    response = client.post(
        "/api/v1/exceptions",
        headers=client_user["headers"],
        json={"exception_code": "EXC-X", "client_id": two_clients["b"]},
    )
    assert response.status_code in (403, 401)


def test_unknown_exception_is_not_found(client, founder_headers):
    response = client.get(f"/api/v1/exceptions/{uuid.uuid4()}", headers=founder_headers)
    assert response.status_code == 404


def test_exceptions_require_authentication(client):
    assert client.get("/api/v1/exceptions").status_code == 401
