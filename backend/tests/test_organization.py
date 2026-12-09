from __future__ import annotations


EXPECTED_DEPARTMENTS = {"EX", "CG", "CX", "FO", "RC", "TA", "CS"}


def test_seeded_departments(client, founder_headers):
    response = client.get("/api/v1/departments", headers=founder_headers)
    assert response.status_code == 200
    departments = response.json()
    assert len(departments) == 7
    assert {department["department_code"] for department in departments} == EXPECTED_DEPARTMENTS
    finance = next(d for d in departments if d["department_code"] == "FO")
    assert finance["department_name"] == "Finance Operations"
    assert finance["head_agent_role_id"] is not None


def test_positions_count_and_filter(client, founder_headers):
    response = client.get("/api/v1/positions", headers=founder_headers)
    assert response.status_code == 200
    assert len(response.json()) == 81
    finance = client.get("/api/v1/positions?department_code=FO", headers=founder_headers)
    assert finance.status_code == 200
    assert len(finance.json()) == 35


def test_org_chart_reports_every_role(client, founder_headers):
    response = client.get("/api/v1/org-chart", headers=founder_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["organization"] == "AI Finance Operations Agency"
    assert len(body["departments"]) == 7
    assert len(body["reporting_lines"]) == 81
    by_code = {line["code"]: line for line in body["reporting_lines"]}
    assert by_code["EX-01"]["reports_to"] == "Founder & CEO"
    assert by_code["FO-01"]["reports_to"] == "Founder & CEO"
    assert by_code["FO-04"]["reports_to"] == "FO-02"


def test_create_and_update_department(client, founder_headers):
    created = client.post(
        "/api/v1/departments",
        headers=founder_headers,
        json={"department_code": "QA", "department_name": "Quality Assurance", "source_reference": "test"},
    )
    assert created.status_code == 201, created.text
    department_id = created.json()["id"]

    duplicate = client.post(
        "/api/v1/departments", headers=founder_headers, json={"department_code": "QA", "department_name": "Again"}
    )
    assert duplicate.status_code == 409

    updated = client.patch(
        f"/api/v1/departments/{department_id}",
        headers=founder_headers,
        json={"department_name": "Quality Assurance Unit"},
    )
    assert updated.status_code == 200
    assert updated.json()["department_name"] == "Quality Assurance Unit"


def test_reporting_relationship_endpoint(client, founder_headers):
    response = client.get("/api/v1/reporting-relationships", headers=founder_headers)
    assert response.status_code == 200
    assert len(response.json()) == 81
