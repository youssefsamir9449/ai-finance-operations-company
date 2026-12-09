from __future__ import annotations

import pytest
from sqlalchemy import text

from tests.conftest import scoped_rows


def test_founder_sees_every_client(client, founder_headers, two_clients):
    response = client.get("/api/v1/clients", headers=founder_headers)
    assert response.status_code == 200
    ids = {row["id"] for row in response.json()}
    assert set(two_clients.values()) <= ids


def test_client_user_sees_only_own_tenant(client, client_user, two_clients):
    response = client.get("/api/v1/clients", headers=client_user["headers"])
    assert response.status_code == 200
    assert [row["id"] for row in response.json()] == [two_clients["a"]]

    own = client.get(
        f"/api/v1/clients/{two_clients['a']}/engagements", headers=client_user["headers"]
    )
    assert own.status_code == 200
    assert len(own.json()) == 1

    other = client.get(
        f"/api/v1/clients/{two_clients['b']}/engagements", headers=client_user["headers"]
    )
    assert other.status_code == 404


def test_client_user_cannot_write_corporate_registry(client, client_user):
    response = client.post(
        "/api/v1/departments",
        headers=client_user["headers"],
        json={"department_code": "ZZ", "department_name": "Should Not Exist"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "PERMISSION_DENIED"


def test_row_level_security_filters_by_tenant(runtime_engine, two_clients):
    rows = scoped_rows(runtime_engine, two_clients["a"], "core.engagements")
    assert rows, "tenant A should see its own engagement"
    assert {str(row.tenant_id) for row in rows} == {two_clients["a"]}

    other_rows = scoped_rows(runtime_engine, two_clients["b"], "core.engagements")
    assert {str(row.tenant_id) for row in other_rows} == {two_clients["b"]}


def test_row_level_security_blocks_cross_tenant_insert(runtime_engine, two_clients):
    with runtime_engine.connect() as connection:
        connection.execute(
            text("SELECT set_config('app.tenant_id', :t, true)"), {"t": two_clients["a"]}
        )
        with pytest.raises(Exception) as excinfo:
            connection.execute(
                text(
                    "INSERT INTO core.engagements (id, tenant_id, client_id, name, status, created_at, updated_at) "
                    "VALUES (gen_random_uuid(), :tenant, :tenant, 'sneaky', 'active', now(), now())"
                ),
                {"tenant": two_clients["b"]},
            )
        assert "row-level security" in str(excinfo.value).lower()
        connection.rollback()


def test_corporate_scope_sees_all_tenants(runtime_engine, two_clients):
    rows = scoped_rows(runtime_engine, None, "core.engagements")
    tenants = {str(row.tenant_id) for row in rows}
    assert set(two_clients.values()) <= tenants


def test_readiness_checks_gate_activation(client, founder_headers):
    created = client.post(
        "/api/v1/clients",
        headers=founder_headers,
        json={"client_code": "CL-GATE", "legal_name": "Gate Test Ltd", "data_classification": "synthetic"},
    )
    assert created.status_code == 201
    client_id = created.json()["id"]

    for status in ("qualified", "proposal", "contract_pending", "onboarding"):
        step = client.post(
            f"/api/v1/clients/{client_id}/status", headers=founder_headers, json={"status": status}
        )
        assert step.status_code == 200, step.text

    blocked = client.post(
        f"/api/v1/clients/{client_id}/status", headers=founder_headers, json={"status": "active"}
    )
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "RULE_VIOLATION"
    assert set(blocked.json()["error"]["details"]["unmet_checks"]) == {
        "contract",
        "onboarding",
        "security",
        "service_readiness",
    }

    for check in ("contract", "onboarding", "security", "service_readiness"):
        response = client.post(
            f"/api/v1/clients/{client_id}/readiness",
            headers=founder_headers,
            json={"check_type": check, "status": "passed", "evidence_reference": f"EV-{check}"},
        )
        assert response.status_code == 200, response.text

    activated = client.post(
        f"/api/v1/clients/{client_id}/status", headers=founder_headers, json={"status": "active"}
    )
    assert activated.status_code == 200
    assert activated.json()["status"] == "active"
    assert activated.json()["activated_at"] is not None


def test_client_lifecycle_cannot_skip_steps(client, founder_headers):
    created = client.post(
        "/api/v1/clients",
        headers=founder_headers,
        json={"client_code": "CL-SKIP", "legal_name": "Skip Test Ltd", "data_classification": "synthetic"},
    )
    client_id = created.json()["id"]
    response = client.post(
        f"/api/v1/clients/{client_id}/status", headers=founder_headers, json={"status": "active"}
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "RULE_VIOLATION"
