"""An instance id in a request is checked against the row it lands on.

``ops.tasks.assigned_agent_instance_id`` and ``core.agent_sessions.agent_instance_id``
both copied an id straight out of the request payload, so a task or a session in
one client's tenant could name another client's agent. It was harmless only
because the runner ignores both fields, which is not a property to rely on.
"""
from __future__ import annotations

import uuid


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


def test_a_task_cannot_be_assigned_to_another_clients_instance(client, founder_headers, two_clients):
    role = _role(client, founder_headers)
    theirs = _instance(client, founder_headers, role["id"], two_clients["b"], "FO-05 b instance")
    task = _task(client, founder_headers, two_clients["a"])

    refused = client.post(
        f"/api/v1/tasks/{task['id']}/assign",
        headers=founder_headers,
        json={"agent_instance_id": theirs["id"]},
    )
    assert refused.status_code == 422, refused.text
    assert refused.json()["error"]["code"] == "VALIDATION_FAILED"

    # Nothing was written on the way to the refusal.
    after = client.get(f"/api/v1/tasks/{task['id']}", headers=founder_headers).json()
    assert after["assigned_agent_instance_id"] is None

    # The tenant's own instance is still assigned, so the check is a boundary and
    # not a wall.
    mine = _instance(client, founder_headers, role["id"], two_clients["a"], "FO-05 a instance")
    accepted = client.post(
        f"/api/v1/tasks/{task['id']}/assign",
        headers=founder_headers,
        json={"agent_instance_id": mine["id"], "agent_role_id": role["id"]},
    )
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["assigned_agent_instance_id"] == mine["id"]


def test_a_task_cannot_name_an_instance_of_another_role(client, founder_headers, two_clients):
    role = _role(client, founder_headers)
    other = _role(client, founder_headers, "FO-06")
    instance = _instance(client, founder_headers, other["id"], two_clients["a"], "FO-06 a instance")
    task = _task(client, founder_headers, two_clients["a"])

    refused = client.post(
        f"/api/v1/tasks/{task['id']}/assign",
        headers=founder_headers,
        json={"agent_instance_id": instance["id"], "agent_role_id": role["id"]},
    )
    assert refused.status_code == 422, refused.text
    assert "agent role" in refused.json()["error"]["message"]


def test_a_session_cannot_name_another_clients_instance(client, founder_headers, two_clients):
    role = _role(client, founder_headers)
    theirs = _instance(client, founder_headers, role["id"], two_clients["b"], "FO-05 b session instance")

    refused = client.post(
        "/api/v1/agent-sessions",
        headers=founder_headers,
        json={
            "agent_role_id": role["id"],
            "client_id": two_clients["a"],
            "agent_instance_id": theirs["id"],
        },
    )
    assert refused.status_code == 422, refused.text
    assert refused.json()["error"]["code"] == "VALIDATION_FAILED"

    mine = _instance(client, founder_headers, role["id"], two_clients["a"], "FO-05 a session instance")
    opened = client.post(
        "/api/v1/agent-sessions",
        headers=founder_headers,
        json={
            "agent_role_id": role["id"],
            "client_id": two_clients["a"],
            "agent_instance_id": mine["id"],
        },
    )
    assert opened.status_code == 201, opened.text
    assert opened.json()["agent_instance_id"] == mine["id"]


def test_a_session_cannot_name_an_instance_of_another_role(client, founder_headers, two_clients):
    role = _role(client, founder_headers)
    other = _role(client, founder_headers, "FO-06")
    instance = _instance(client, founder_headers, other["id"], two_clients["a"], "FO-06 a session instance")

    refused = client.post(
        "/api/v1/agent-sessions",
        headers=founder_headers,
        json={
            "agent_role_id": role["id"],
            "client_id": two_clients["a"],
            "agent_instance_id": instance["id"],
        },
    )
    assert refused.status_code == 422, refused.text
    assert "agent role" in refused.json()["error"]["message"]
