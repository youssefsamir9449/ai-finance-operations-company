from __future__ import annotations


def test_permission_catalog_is_four_categories_by_ten_resources(client, founder_headers):
    response = client.get("/api/v1/permissions", headers=founder_headers)
    assert response.status_code == 200
    permissions = response.json()
    assert len(permissions) == 40
    categories = {permission["action"] for permission in permissions}
    assert categories == {"read", "prepare", "controlled_write", "restricted_action"}
    resources = {permission["resource"] for permission in permissions}
    assert resources == {
        "identity",
        "organization",
        "agent",
        "client",
        "task",
        "workflow",
        "approval",
        "document",
        "reporting",
        "security",
    }


def test_system_roles_are_seeded(client, founder_headers):
    response = client.get("/api/v1/roles", headers=founder_headers)
    assert response.status_code == 200
    roles = {role["code"]: role for role in response.json()}
    assert set(roles) >= {
        "founder",
        "client_owner",
        "client_finance_manager",
        "client_authorized_approver",
        "client_document_contributor",
        "client_report_viewer",
    }
    assert len(roles["founder"]["permissions"]) == 40
    assert roles["client_report_viewer"]["permissions"]


def test_anonymous_access_is_rejected(client):
    for path in ("/api/v1/permissions", "/api/v1/agents", "/api/v1/clients", "/api/v1/roles"):
        assert client.get(path).status_code == 401


def test_missing_permission_is_forbidden_with_detail(client, client_user):
    response = client.get("/api/v1/permissions", headers=client_user["headers"])
    assert response.status_code == 403
    body = response.json()
    assert body["error"]["code"] == "PERMISSION_DENIED"
    assert body["error"]["details"]["required_permission"] == "identity:read"


def test_role_permission_change_requires_approval(client, founder_headers, second_founder_headers):
    roles = {role["code"]: role for role in client.get("/api/v1/roles", headers=founder_headers).json()}
    role_id = roles["client_report_viewer"]["id"]

    without = client.put(
        f"/api/v1/roles/{role_id}/permissions",
        headers=founder_headers,
        json={"permission_codes": ["client:read"]},
    )
    assert without.status_code == 409
    assert without.json()["error"]["code"] == "APPROVAL_REQUIRED"

    approval = client.post(
        "/api/v1/approvals",
        headers=founder_headers,
        json={
            "activity": "Agent permissions",
            "approval_type": "founder",
            "requested_action": "role.permissions.update",
            "target_type": "role",
            "target_id": role_id,
        },
    )
    assert approval.status_code == 201, approval.text
    approval_id = approval.json()["id"]

    decided = client.post(
        f"/api/v1/approvals/{approval_id}/decide",
        headers=second_founder_headers,
        json={"decision": "approved", "decision_reason": "test"},
    )
    assert decided.status_code == 200

    applied = client.put(
        f"/api/v1/roles/{role_id}/permissions",
        headers=founder_headers,
        json={"permission_codes": ["client:read"], "approval_request_id": approval_id},
    )
    assert applied.status_code == 200, applied.text
    assert [permission["permission_code"] for permission in applied.json()["permissions"]] == ["client:read"]

    unknown = client.put(
        f"/api/v1/roles/{role_id}/permissions",
        headers=founder_headers,
        json={"permission_codes": ["nope:nope"], "approval_request_id": approval_id},
    )
    assert unknown.status_code in {409, 422}


def test_create_user_rejects_unknown_role(client, founder_headers):
    response = client.post(
        "/api/v1/users",
        headers=founder_headers,
        json={
            "email": "unknown-role@test.local",
            "password": "a-long-enough-password",
            "role_codes": ["does_not_exist"],
        },
    )
    assert response.status_code == 422
