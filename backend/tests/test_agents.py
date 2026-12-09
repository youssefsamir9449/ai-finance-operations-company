from __future__ import annotations


def test_registry_holds_all_eighty_one_roles(client, founder_headers):
    response = client.get("/api/v1/agents", headers=founder_headers)
    assert response.status_code == 200
    roles = response.json()
    assert len(roles) == 81
    assert {role["agent_code"][:2] for role in roles} == {"EX", "CG", "CX", "FO", "RC", "TA", "CS"}
    assert all(role["status"] == "proposed" for role in roles)


def test_filter_agents_by_department(client, founder_headers):
    response = client.get("/api/v1/agents?department_code=FO", headers=founder_headers)
    assert response.status_code == 200
    assert len(response.json()) == 35
    search = client.get("/api/v1/agents?q=Chief%20of%20Staff", headers=founder_headers)
    assert search.status_code == 200
    assert [role["agent_code"] for role in search.json()] == ["EX-01"]


def test_role_carries_job_specification(client, founder_headers):
    roles = client.get("/api/v1/agents", headers=founder_headers).json()
    ex01 = next(role for role in roles if role["agent_code"] == "EX-01")
    assert ex01["mission"].startswith("Coordinate the AI organization")
    assert len(ex01["responsibilities"]) == 12
    assert ex01["reports_to_label"] == "Founder & CEO"
    assert ex01["priority"] == "Critical"


def test_register_agent_role_and_duplicate(client, founder_headers):
    departments = client.get("/api/v1/departments", headers=founder_headers).json()
    finance = next(d for d in departments if d["department_code"] == "FO")
    payload = {
        "agent_code": "FO-99",
        "agent_name": "Test Specialist",
        "department_id": finance["id"],
        "job_title": "Test Specialist",
        "manager_agent_code": "FO-02",
        "mission": "Only the fields supplied are stored.",
    }
    created = client.post("/api/v1/agents", headers=founder_headers, json=payload)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["manager_role_id"] is not None
    # Fields the caller did not state stay null rather than being invented.
    assert body["tools"] is None
    assert body["kpis"] is None
    duplicate = client.post("/api/v1/agents", headers=founder_headers, json=payload)
    assert duplicate.status_code == 409


def test_agent_status_lifecycle(client, founder_headers):
    departments = client.get("/api/v1/departments", headers=founder_headers).json()
    finance = next(d for d in departments if d["department_code"] == "FO")
    created = client.post(
        "/api/v1/agents",
        headers=founder_headers,
        json={
            "agent_code": "FO-98",
            "agent_name": "Lifecycle Probe",
            "department_id": finance["id"],
            "job_title": "Lifecycle Probe",
        },
    )
    agent_id = created.json()["id"]

    skip = client.post(
        f"/api/v1/agents/{agent_id}/status", headers=founder_headers, json={"status": "active"}
    )
    assert skip.status_code == 409
    assert skip.json()["error"]["code"] == "RULE_VIOLATION"

    for status in ("development", "testing", "pilot", "active"):
        response = client.post(
            f"/api/v1/agents/{agent_id}/status", headers=founder_headers, json={"status": status}
        )
        assert response.status_code == 200, response.text
        assert response.json()["status"] == status

    suspended = client.post(
        f"/api/v1/agents/{agent_id}/status",
        headers=founder_headers,
        json={"status": "suspended", "reason": "control test"},
    )
    assert suspended.status_code == 200
    retired = client.post(
        f"/api/v1/agents/{agent_id}/status", headers=founder_headers, json={"status": "retired"}
    )
    assert retired.status_code == 200
    blocked = client.post(
        f"/api/v1/agents/{agent_id}/status", headers=founder_headers, json={"status": "active"}
    )
    assert blocked.status_code == 409


def test_agent_versions(client, founder_headers):
    roles = client.get("/api/v1/agents?q=EX-01", headers=founder_headers).json()
    agent_id = roles[0]["id"]

    # Every seeded role already carries version 1, a draft from the workforce spec.
    seeded = client.get(f"/api/v1/agents/{agent_id}/versions", headers=founder_headers)
    assert seeded.status_code == 200
    assert [version["version_number"] for version in seeded.json()] == [1]
    assert seeded.json()[0]["status"] == "draft"

    created = client.post(
        f"/api/v1/agents/{agent_id}/versions",
        json={"version_number": 2, "configuration": {"profile": "test-profile"}},
        headers=founder_headers,
    )
    assert created.status_code == 201, created.text
    versions = client.get(f"/api/v1/agents/{agent_id}/versions", headers=founder_headers)
    assert versions.status_code == 200
    assert [version["version_number"] for version in versions.json()] == [1, 2]


def test_duplicate_agent_version_is_a_conflict_not_a_crash(client, founder_headers):
    """A version number the registry already holds is a 409.

    It used to escape as a 500 from the unique constraint, which told the caller
    nothing about what to do next.
    """
    roles = client.get("/api/v1/agents?q=EX-01", headers=founder_headers).json()
    agent_id = roles[0]["id"]
    duplicate = client.post(
        f"/api/v1/agents/{agent_id}/versions",
        json={"version_number": 1, "configuration": {"profile": "duplicate"}},
        headers=founder_headers,
    )
    assert duplicate.status_code == 409, duplicate.text
    versions = client.get(f"/api/v1/agents/{agent_id}/versions", headers=founder_headers).json()
    assert [version["version_number"] for version in versions].count(1) == 1
    assert all(version["configuration"] != {"profile": "duplicate"} for version in versions)


def _make_role(client, founder_headers, code: str) -> str:
    departments = client.get("/api/v1/departments", headers=founder_headers).json()
    finance = next(d for d in departments if d["department_code"] == "FO")
    created = client.post(
        "/api/v1/agents",
        headers=founder_headers,
        json={
            "agent_code": code,
            "agent_name": "Action Probe",
            "department_id": finance["id"],
            "job_title": "Action Probe",
        },
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def test_suspend_and_activate_are_their_own_actions(client, founder_headers):
    """The workforce screen's suspend and activate buttons hit dedicated routes.

    TIS-001 F-03 lists Suspend and Request Activation as role actions, so each
    has an endpoint of its own instead of the screen posting a free-form status.
    """
    agent_id = _make_role(client, founder_headers, "FO-97")

    # A proposed role cannot be suspended: it was never running.
    refused = client.post(f"/api/v1/agents/{agent_id}/suspend", headers=founder_headers)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"

    for status in ("development", "testing", "pilot", "active"):
        promoted = client.post(
            f"/api/v1/agents/{agent_id}/status", headers=founder_headers, json={"status": status}
        )
        assert promoted.status_code == 200, promoted.text

    suspended = client.post(f"/api/v1/agents/{agent_id}/suspend", headers=founder_headers)
    assert suspended.status_code == 200, suspended.text
    assert suspended.json()["status"] == "suspended"
    # The screen reads the registry, so the registry has to agree with the action.
    listed = client.get(f"/api/v1/agents/{agent_id}", headers=founder_headers).json()
    assert listed["status"] == "suspended"

    activated = client.post(f"/api/v1/agents/{agent_id}/activate", headers=founder_headers)
    assert activated.status_code == 200, activated.text
    assert activated.json()["status"] == "active"

    # Activating a running role is a conflict, not a silent no-op.
    again = client.post(f"/api/v1/agents/{agent_id}/activate", headers=founder_headers)
    assert again.status_code == 409


def test_versions_list_carries_the_prompt_the_screen_shows(client, founder_headers):
    """TIS-001 F-03 "Review Prompt Version" is about the prompt itself.

    The screen shows the words that are in force, so the list carries them. A
    version registered without a prompt reports null rather than an invented one.
    """
    roles = client.get("/api/v1/agents?q=CG-01", headers=founder_headers).json()
    agent_id = roles[0]["id"]
    seeded = client.get(f"/api/v1/agents/{agent_id}/versions", headers=founder_headers)
    assert seeded.status_code == 200
    first = seeded.json()[0]
    assert set(first) == {
        "id",
        "version_number",
        "status",
        "approved_at",
        "system_prompt",
        "configuration",
        "created_at",
    }
    assert first["system_prompt"].startswith("You are ")

    created = client.post(
        f"/api/v1/agents/{agent_id}/versions",
        json={"version_number": 2, "configuration": {"profile": "no-prompt"}},
        headers=founder_headers,
    )
    assert created.status_code == 201, created.text
    versions = client.get(f"/api/v1/agents/{agent_id}/versions", headers=founder_headers).json()
    second = next(version for version in versions if version["version_number"] == 2)
    # Nothing was stated, so nothing is invented.
    assert second["system_prompt"] is None
