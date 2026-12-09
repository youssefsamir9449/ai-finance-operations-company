"""Dashboard API (TIS-001 Part 6.12).

Every assertion compares the dashboard against the same data read through the
list endpoints, so the dashboard cannot drift into a number of its own.
"""
from __future__ import annotations

import uuid


def test_company_overview_shape_and_measured_counts(client, founder_headers):
    overview = client.get("/api/v1/dashboard/company", headers=founder_headers)
    assert overview.status_code == 200
    body = overview.json()

    agents = client.get("/api/v1/agents", headers=founder_headers).json()
    assert body["agents"]["total"] == len(agents)

    clients = client.get("/api/v1/clients", headers=founder_headers).json()
    assert body["clients"]["total"] == len(clients)

    tasks = client.get("/api/v1/tasks", headers=founder_headers).json()
    assert body["tasks"]["total"] == len(tasks)

    pending = client.get("/api/v1/approvals?status=pending", headers=founder_headers).json()
    assert body["approvals"]["pending"] == len(pending)

    assert isinstance(body["departments"], int) and body["departments"] > 0
    assert "today_start" in body["costs"]["windows"]
    assert body["system_health"]["database"] == "ok"
    assert body["system_health"]["kill_switch_count"] == 5


def test_overview_counts_follow_new_records(client, founder_headers):
    before = client.get("/api/v1/dashboard/company", headers=founder_headers).json()

    created = client.post(
        "/api/v1/exceptions",
        headers=founder_headers,
        json={"exception_code": f"EXC-{uuid.uuid4().hex[:6]}", "severity": "critical", "status": "open"},
    )
    assert created.status_code == 201

    after = client.get("/api/v1/dashboard/company", headers=founder_headers).json()
    assert after["exceptions"]["total"] == before["exceptions"]["total"] + 1
    assert after["exceptions"]["by_severity"]["critical"] >= 1


def test_approval_dashboard_matches_the_queues(client, founder_headers):
    summary = client.get("/api/v1/dashboard/approvals", headers=founder_headers)
    assert summary.status_code == 200
    queues = client.get("/api/v1/approvals/queues", headers=founder_headers).json()
    queue_total = sum(queue["count"] for queue in queues)
    # A request can sit in two queues (founder type with an amount), so the
    # queue sum is an upper bound on distinct pending requests.
    assert summary.json()["pending"] <= queue_total


def test_agent_dashboard_reports_the_role_registry(client, founder_headers):
    body = client.get("/api/v1/dashboard/agents", headers=founder_headers).json()
    roles = client.get("/api/v1/agents", headers=founder_headers).json()
    assert body["roles"]["total"] == len(roles)
    assert body["runs_last_7_days"] >= body["runs_last_24h"]


def test_costs_and_health_endpoints(client, founder_headers):
    costs = client.get("/api/v1/dashboard/costs", headers=founder_headers)
    assert costs.status_code == 200
    assert "month_start" in costs.json()["windows"]

    health = client.get("/api/v1/dashboard/system-health", headers=founder_headers)
    assert health.status_code == 200
    assert health.json()["database"] == "ok"


def test_company_overview_is_the_founders_view(client, client_user):
    for path in ("/company", "/costs", "/agents", "/system-health"):
        response = client.get(f"/api/v1/dashboard{path}", headers=client_user["headers"])
        assert response.status_code == 403, path
        assert response.json()["error"]["code"] == "PERMISSION_DENIED"


def test_dashboard_requires_authentication(client):
    assert client.get("/api/v1/dashboard/company").status_code == 401
