from __future__ import annotations


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["auth_provider"] == "local"


def test_health_db_reports_runtime_role_and_rls(client):
    response = client.get("/api/v1/health/db")
    assert response.status_code == 200
    body = response.json()
    assert body["runtime_role"] == "acos_app"
    assert body["tables_with_rls"] >= 12
    assert "PostgreSQL" in body["database"]
