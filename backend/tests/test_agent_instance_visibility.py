"""The registry says which instance the runner actually uses.

The unique index allows a client to hold several instances of one role under
different names, while the runner uses only the name it derives from the role and
the tenant. An instance an operator registered under any other name is never used
for a run: it quietly collects nothing, and before this flag nothing said so.
"""
from __future__ import annotations

import uuid

from app.modules.agents.naming import runtime_instance_name


def _role(client, headers, code: str = "FO-05") -> dict:
    roles = client.get(f"/api/v1/agents?q={code}", headers=headers).json()
    assert len(roles) == 1, roles
    return roles[0]


def _instance(client, headers, role_id: str, tenant_id: str | None, name: str) -> dict:
    body = {"agent_role_id": role_id, "name": name}
    if tenant_id is not None:
        body["tenant_id"] = tenant_id
    response = client.post("/api/v1/agent-instances", headers=headers, json=body)
    assert response.status_code == 201, response.text
    return response.json()


def _task(client, headers, client_id: str) -> dict:
    response = client.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "client_id": client_id,
            "task_type": "bank_reconciliation",
            "title": "Reconcile the March bank statement",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_an_instance_registered_under_another_name_is_reported_as_unused(client, founder_headers, two_clients):
    """An operator can register an instance the runner will never use; the row says so."""
    role = _role(client, founder_headers)
    named = _instance(client, founder_headers, role["id"], two_clients["a"], "FO-05 canary instance")
    assert named["used_by_runtime"] is False

    runtime = _instance(
        client,
        founder_headers,
        role["id"],
        two_clients["a"],
        runtime_instance_name(role["agent_code"], uuid.UUID(two_clients["a"])),
    )
    assert runtime["used_by_runtime"] is True

    rows = {
        row["id"]: row
        for row in client.get("/api/v1/agent-instances", headers=founder_headers).json()
    }
    assert rows[named["id"]]["used_by_runtime"] is False
    assert rows[runtime["id"]]["used_by_runtime"] is True


def test_a_corporate_instance_is_the_one_the_runtime_uses_for_a_corporate_role(client, founder_headers):
    role = _role(client, founder_headers)
    corporate = _instance(
        client,
        founder_headers,
        role["id"],
        None,
        runtime_instance_name(role["agent_code"], None),
    )
    assert corporate["used_by_runtime"] is True
