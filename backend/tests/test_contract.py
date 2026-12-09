"""Contract tests for the TIS-001 Part 6 / 7 surface added in Milestone 1-3.

These cover the standard response envelope, the session endpoints, idempotency,
the approval action endpoints and the tenant-safe composite keys.
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.database import apply_scope


def test_success_envelope_shape(client, founder_headers):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    raw = response._response.json()  # the envelope itself, not the payload
    assert raw["success"] is True
    assert raw["error"] is None
    assert raw["meta"]["request_id"]
    assert raw["meta"]["timestamp"].endswith("Z")
    assert raw["data"]["status"] == "ok"
    assert response.headers["X-Request-ID"] == raw["meta"]["request_id"]


def test_error_envelope_shape(client, client_user):
    response = client.get("/api/v1/permissions", headers=client_user["headers"])
    assert response.status_code == 403
    raw = response._response.json()
    assert raw["success"] is False
    assert raw["data"] is None
    assert raw["error"]["code"] == "PERMISSION_DENIED"
    assert raw["error"]["message"]
    assert raw["meta"]["request_id"]


def test_validation_error_uses_the_envelope(client, founder_headers):
    response = client.post("/api/v1/departments", headers=founder_headers, json={})
    assert response.status_code == 422
    raw = response._response.json()
    assert raw["success"] is False
    assert raw["error"]["code"] == "VALIDATION_ERROR"


def test_organization_profile_and_chart(client, founder_headers):
    profile = client.get("/api/v1/organization", headers=founder_headers)
    assert profile.status_code == 200
    assert profile.json()["name"]

    chart = client.get("/api/v1/organization/chart", headers=founder_headers)
    assert chart.status_code == 200
    body = chart.json()
    assert {row["code"] for row in body["departments"]} >= {
        "EX",
        "CG",
        "CX",
        "FO",
        "RC",
        "TA",
        "CS",
    }
    assert len(body["reporting_lines"]) == 81
    by_code = {line["code"]: line for line in body["reporting_lines"]}
    assert by_code["FO-04"]["reports_to"] == "FO-02"
    assert by_code["EX-01"]["relationship_type"] == "direct"


def test_agent_activate_and_suspend(client, founder_headers, admin_session):
    suffix = uuid.uuid4().hex[:4].upper()
    department = client.get("/api/v1/departments?code=FO", headers=founder_headers)
    finance = next(d for d in department.json() if d["department_code"] == "FO")

    created = client.post(
        "/api/v1/agents",
        headers=founder_headers,
        json={
            "agent_code": f"FO-{suffix}",
            "agent_name": "Activation Probe",
            "department_id": finance["id"],
            "job_title": "Probe",
            "manager_agent_code": "FO-02",
        },
    )
    assert created.status_code == 201, created.text
    agent_id = created.json()["id"]

    # The registry only moves along the documented lifecycle, so walk it first.
    for status in ("development", "testing", "pilot"):
        step = client.post(
            f"/api/v1/agents/{agent_id}/status",
            headers=founder_headers,
            json={"status": status},
        )
        assert step.status_code == 200, step.text

    activated = client.post(f"/api/v1/agents/{agent_id}/activate", headers=founder_headers)
    assert activated.status_code == 200, activated.text
    assert activated.json()["status"] == "active"

    suspended = client.post(f"/api/v1/agents/{agent_id}/suspend", headers=founder_headers)
    assert suspended.status_code == 200
    assert suspended.json()["status"] == "suspended"

    apply_scope(admin_session, None, True)
    admin_session.execute(
        text("DELETE FROM core.agent_roles WHERE agent_code = :code"), {"code": f"FO-{suffix}"}
    )
    admin_session.commit()
    apply_scope(admin_session, None, True)


def test_client_services_endpoint(client, founder_headers, two_clients):
    response = client.get(
        f"/api/v1/clients/{two_clients['a']}/services", headers=founder_headers
    )
    assert response.status_code == 200
    assert response.json() == []


def _pending_founder_approval(client, founder_headers, target_id: str) -> dict:
    created = client.post(
        "/api/v1/approvals",
        headers=founder_headers,
        json={
            "activity": "Agent permissions",
            "approval_type": "founder",
            "requested_action": "agent.permissions.update",
            "target_type": "agent_role",
            "target_id": target_id,
            "risk_level": "security",
        },
    )
    assert created.status_code == 201, created.text
    return created.json()


def test_approve_and_reject_endpoints(client, founder_headers, second_founder_headers):
    agent_id = client.get("/api/v1/agents?q=EX-02", headers=founder_headers).json()[0]["id"]

    first = _pending_founder_approval(client, founder_headers, agent_id)
    approved = client.post(
        f"/api/v1/approvals/{first['id']}/approve",
        headers=second_founder_headers,
        json={"decision_reason": "reviewed"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"

    second = _pending_founder_approval(client, founder_headers, agent_id)
    rejected = client.post(
        f"/api/v1/approvals/{second['id']}/reject",
        headers=second_founder_headers,
        json={"decision_reason": "not now"},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"


def test_approval_payload_hash_mismatch_is_refused(client, founder_headers, second_founder_headers):
    agent_id = client.get("/api/v1/agents?q=EX-02", headers=founder_headers).json()[0]["id"]
    request = _pending_founder_approval(client, founder_headers, agent_id)

    mismatch = client.post(
        f"/api/v1/approvals/{request['id']}/approve",
        headers=second_founder_headers,
        json={"payload_hash": "0" * 64},
    )
    assert mismatch.status_code == 409
    assert "no longer matches" in mismatch.json()["error"]["message"]

    matching = client.post(
        f"/api/v1/approvals/{request['id']}/approve",
        headers=second_founder_headers,
        json={"payload_hash": request["payload_hash"]},
    )
    assert matching.status_code == 200
    assert matching.json()["status"] == "approved"


def test_session_listing_and_logout_revokes_the_token(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "founder@test.local", "password": "test-founder-password"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    sessions = client.get("/api/v1/auth/sessions", headers=headers)
    assert sessions.status_code == 200
    assert len(sessions.json()) >= 1

    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def _drop_department(admin_session, code: str) -> None:
    apply_scope(admin_session, None, True)
    admin_session.execute(
        text("DELETE FROM core.departments WHERE department_code = :code"), {"code": code}
    )
    admin_session.commit()
    # the scope is transaction local, so restore it for the next test
    apply_scope(admin_session, None, True)


def test_idempotency_key_replays_the_stored_response(client, founder_headers, admin_session):
    key = uuid.uuid4().hex
    payload = {
        "department_code": f"ID-{key[:4].upper()}",
        "department_name": "Idempotency Probe",
    }
    first = client.post(
        "/api/v1/departments",
        headers={**founder_headers, "Idempotency-Key": key},
        json=payload,
    )
    second = client.post(
        "/api/v1/departments",
        headers={**founder_headers, "Idempotency-Key": key},
        json=payload,
    )
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]

    listed = client.get("/api/v1/departments", headers=founder_headers).json()
    assert [d["department_code"] for d in listed].count(payload["department_code"]) == 1
    _drop_department(admin_session, payload["department_code"])


def test_idempotency_key_reused_with_a_different_payload_conflicts(
    client, founder_headers, admin_session
):
    key = uuid.uuid4().hex
    first = client.post(
        "/api/v1/departments",
        headers={**founder_headers, "Idempotency-Key": key},
        json={"department_code": f"IX-{key[:4].upper()}", "department_name": "First"},
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/departments",
        headers={**founder_headers, "Idempotency-Key": key},
        json={"department_code": f"IY-{key[:4].upper()}", "department_name": "Second"},
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"
    _drop_department(admin_session, f"IX-{key[:4].upper()}")


def test_cross_client_engagement_scope_is_rejected_by_the_database(
    client, founder_headers, two_clients, admin_session
):
    engagement_b = client.get(
        f"/api/v1/clients/{two_clients['b']}/engagements", headers=founder_headers
    ).json()[0]["id"]

    apply_scope(admin_session, None, True)
    with pytest.raises(IntegrityError):
        admin_session.execute(
            text(
                "INSERT INTO service_scopes "
                "(id, tenant_id, client_id, engagement_id, status, created_at, updated_at) "
                "VALUES (gen_random_uuid(), :client_a, :client_a, :engagement_b, "
                "'active', now(), now())"
            ),
            {"client_a": two_clients["a"], "engagement_b": engagement_b},
        )
        admin_session.flush()
    admin_session.rollback()
    apply_scope(admin_session, None, True)


def test_client_users_are_tenant_scoped(client_user, runtime_engine, two_clients):
    from tests.conftest import scoped_rows

    own_tenant = scoped_rows(runtime_engine, client_user["tenant_id"], "identity.client_memberships")
    other_tenant = scoped_rows(runtime_engine, two_clients["b"], "identity.client_memberships")
    assert len(own_tenant) >= 1
    assert other_tenant == []
