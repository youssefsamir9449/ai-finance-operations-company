from __future__ import annotations


def _agent_id(client, founder_headers, query: str) -> str:
    return client.get(f"/api/v1/agents?q={query}", headers=founder_headers).json()[0]["id"]


def test_approval_matrix_is_seeded_from_the_blueprint(client, founder_headers):
    response = client.get("/api/v1/approval-policies", headers=founder_headers)
    assert response.status_code == 200
    policies = {policy["activity"]: policy for policy in response.json()}
    assert len(policies) == 11
    assert policies["Bank transfer"]["approval_authority"] == "Client human signatory"
    assert policies["Bank transfer"]["approval_type"] == "client"
    assert policies["Bank transfer"]["authority_level"] == "level_4_human_only"
    assert policies["Pricing proposal"]["approval_type"] == "founder"
    assert policies["Invoice extraction"]["approval_type"] is None
    assert policies["Invoice extraction"]["authority_level"] == "level_2_controlled"


def test_restricted_action_requires_approved_request(client, founder_headers, second_founder_headers):
    agent_id = _agent_id(client, founder_headers, "EX-02")

    blocked = client.put(
        f"/api/v1/agents/{agent_id}/permissions",
        headers=founder_headers,
        json={"permissions": [{"permission_code": "client:read"}]},
    )
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "APPROVAL_REQUIRED"

    request = client.post(
        "/api/v1/approvals",
        headers=founder_headers,
        json={
            "activity": "Agent permissions",
            "approval_type": "founder",
            "requested_action": "agent.permissions.update",
            "target_type": "agent_role",
            "target_id": agent_id,
            "risk_level": "security",
        },
    )
    assert request.status_code == 201
    request_id = request.json()["id"]
    assert request.json()["status"] == "pending"
    assert request.json()["payload_hash"]

    still_pending = client.put(
        f"/api/v1/agents/{agent_id}/permissions",
        headers=founder_headers,
        json={"permissions": [{"permission_code": "client:read"}], "approval_request_id": request_id},
    )
    assert still_pending.status_code == 409
    assert "pending" in still_pending.json()["error"]["message"]

    approved = client.post(
        f"/api/v1/approvals/{request_id}/decide",
        headers=second_founder_headers,
        json={"decision": "approved", "decision_reason": "unit test"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    applied = client.put(
        f"/api/v1/agents/{agent_id}/permissions",
        headers=founder_headers,
        json={"permissions": [{"permission_code": "client:read"}], "approval_request_id": request_id},
    )
    assert applied.status_code == 200, applied.text
    assert [entry["permission_code"] for entry in applied.json()] == ["client:read"]

    detail = client.get(f"/api/v1/approvals/{request_id}", headers=founder_headers).json()
    assert detail["execution_status"] == "executed"
    decisions = client.get(
        f"/api/v1/approvals/{request_id}/decisions", headers=founder_headers
    ).json()
    assert len(decisions) == 1
    assert decisions[0]["decision"] == "approved"

    replay = client.put(
        f"/api/v1/agents/{agent_id}/permissions",
        headers=founder_headers,
        json={"permissions": [{"permission_code": "client:read"}], "approval_request_id": request_id},
    )
    assert replay.status_code == 409


def test_approval_cannot_be_reused_for_a_different_target(client, founder_headers, second_founder_headers):
    agent_a = _agent_id(client, founder_headers, "EX-03")
    agent_b = _agent_id(client, founder_headers, "EX-04")
    request = client.post(
        "/api/v1/approvals",
        headers=founder_headers,
        json={
            "activity": "Agent permissions",
            "approval_type": "founder",
            "requested_action": "agent.permissions.update",
            "target_type": "agent_role",
            "target_id": agent_a,
        },
    )
    request_id = request.json()["id"]
    client.post(
        f"/api/v1/approvals/{request_id}/decide",
        headers=second_founder_headers,
        json={"decision": "approved"},
    )
    mismatched = client.put(
        f"/api/v1/agents/{agent_b}/permissions",
        headers=founder_headers,
        json={"permissions": [{"permission_code": "client:read"}], "approval_request_id": request_id},
    )
    assert mismatched.status_code == 409
    assert "new approval" in mismatched.json()["error"]["message"]


def test_double_decision_is_rejected(client, founder_headers, second_founder_headers):
    request = client.post(
        "/api/v1/approvals",
        headers=founder_headers,
        json={
            "activity": "Pricing proposal",
            "approval_type": "founder",
            "requested_action": "pricing.propose",
            "target_type": "proposal",
            "target_id": "PROP-1",
            "amount": "1500.00",
            "currency": "EGP",
        },
    )
    request_id = request.json()["id"]
    first = client.post(
        f"/api/v1/approvals/{request_id}/decide",
        headers=second_founder_headers,
        json={"decision": "rejected", "decision_reason": "too low"},
    )
    assert first.status_code == 200
    second = client.post(
        f"/api/v1/approvals/{request_id}/decide",
        headers=second_founder_headers,
        json={"decision": "approved"},
    )
    assert second.status_code == 409


def test_client_approval_must_be_decided_inside_the_tenant(client, founder_headers, second_founder_headers, client_user, two_clients):
    request = client.post(
        "/api/v1/approvals",
        headers=founder_headers,
        json={
            "activity": "Payment proposal",
            "approval_type": "client",
            "requested_action": "payment.propose",
            "target_type": "payment",
            "target_id": "PAY-1",
            "tenant_id": two_clients["a"],
            "amount": "2500.00",
            "currency": "EGP",
            "beneficiary": "Supplier X",
        },
    )
    assert request.status_code == 201, request.text
    request_id = request.json()["id"]

    # The founder is not a substitute for the client's own decision-maker.
    founder_attempt = client.post(
        f"/api/v1/approvals/{request_id}/decide",
        headers=second_founder_headers,
        json={"decision": "approved"},
    )
    assert founder_attempt.status_code == 403

    client_attempt = client.post(
        f"/api/v1/approvals/{request_id}/decide",
        headers=client_user["headers"],
        json={"decision": "approved", "decision_reason": "ok to pay"},
    )
    assert client_attempt.status_code == 200
    assert client_attempt.json()["status"] == "approved"


def test_external_professional_approval_is_not_available_in_phase_one(client, founder_headers, second_founder_headers):
    request = client.post(
        "/api/v1/approvals",
        headers=founder_headers,
        json={
            "activity": "Statutory audit opinion",
            "approval_type": "external_professional",
            "requested_action": "audit.opinion",
            "target_type": "report",
            "target_id": "RPT-1",
        },
    )
    assert request.status_code == 201
    decided = client.post(
        f"/api/v1/approvals/{request.json()['id']}/decide",
        headers=second_founder_headers,
        json={"decision": "approved"},
    )
    assert decided.status_code == 403
    assert "external professional" in decided.json()["error"]["message"]


def test_pending_approvals_are_listed(client, founder_headers):
    response = client.get("/api/v1/approvals?status=pending", headers=founder_headers)
    assert response.status_code == 200
    assert all(item["status"] == "pending" for item in response.json())
