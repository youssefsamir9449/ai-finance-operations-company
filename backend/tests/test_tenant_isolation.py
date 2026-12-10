"""Tenant isolation acceptance tests (TIS-001 Part 5.4).

The eight required checks, one test each, in the document's own terms. Some are
also covered elsewhere in the suite; this file states all eight in one place.

The eighth is a cross-tenant **document tool** check, not a knowledge-table
check. ``knowledge.knowledge_versions`` has no application read path to
exercise, so its behavioural isolation is unproven; R3 records the table as
reserved in ``app.modules.knowledge``.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import select, text

from tests.conftest import scoped_rows


@pytest.fixture(scope="module", autouse=True)
def _restore_seeded_agent_state(seeded_agent_state):
    """The agent test approves a seeded version; the seeded draft state is restored after."""
    return seeded_agent_state


def _document(db, client_id: uuid.UUID, code: str) -> uuid.UUID:
    from app.modules.documents.models import Document

    document = Document(
        client_id=client_id,
        document_code=code,
        document_type="bank_statement",
        file_name=f"{code}.csv",
        mime_type="text/csv",
        file_size=128,
        storage_key=f"tests/{code}.csv",
        checksum_sha256="a" * 64,
        processing_status="received",
    )
    db.add(document)
    db.flush()
    return document.id


def _task(db, client_id: uuid.UUID, title: str) -> uuid.UUID:
    from app.modules.tasks.models import Task, TaskStatus

    task = Task(
        client_id=client_id,
        tenant_id=client_id,
        task_code=f"T-{uuid.uuid4().hex[:6]}",
        task_type="bank_reconciliation",
        title=title,
        status=TaskStatus.PENDING,
        scope_type="client",
    )
    db.add(task)
    db.flush()
    return task.id


def test_client_a_cannot_read_client_b_records(client, client_user, two_clients):
    response = client.get(f"/api/v1/clients/{two_clients['b']}", headers=client_user["headers"])
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_client_a_cannot_modify_client_b_records(client, client_user, two_clients):
    response = client.patch(
        f"/api/v1/clients/{two_clients['b']}",
        headers=client_user["headers"],
        json={"legal_name": "Changed By Another Tenant"},
    )
    assert response.status_code in {403, 404}
    assert response.json()["success"] is False


def test_client_a_cannot_access_client_b_documents(runtime_engine, two_clients, db):
    document_id = _document(db, uuid.UUID(two_clients["b"]), "B-STATEMENT")
    db.commit()  # the scoped reads below run on another connection
    visible_to_a = {str(row.id) for row in scoped_rows(runtime_engine, two_clients["a"], "docs.documents")}
    visible_to_b = {str(row.id) for row in scoped_rows(runtime_engine, two_clients["b"], "docs.documents")}
    assert str(document_id) not in visible_to_a
    assert str(document_id) in visible_to_b


def test_client_a_agent_cannot_retrieve_client_b_document_through_the_tool(db, two_clients):
    """Cross-tenant document retrieval through the agent tool gateway.

    The agent is scoped to client A and asks ``read_document`` for a document
    that belongs to client B; the gateway refuses with ``tenant_violation``.
    This proves document-tool isolation. It reads no row of
    ``knowledge.knowledge_versions``, and the knowledge module has no retrieval
    path for a test to exercise (see ``app.modules.knowledge`` and R3 in the
    architecture gap analysis).
    """
    from app.agent_runtime import gateway
    from app.agent_runtime.gateway import ToolContext
    from app.agent_runtime.loader import load_configuration
    from app.modules.agents.models import AgentPermission, AgentRole, AgentVersion

    role = db.execute(select(AgentRole).where(AgentRole.agent_code == "FO-04")).scalar_one()
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id)
    ).scalars().first()
    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    version.configuration = {"model_name": "scripted-model", "max_model_calls": 2}
    db.add(AgentPermission(agent_role_id=role.id, permission_code="read_document"))
    db.flush()

    document_id = _document(db, uuid.UUID(two_clients["b"]), "B-KNOWLEDGE")
    configuration = load_configuration(db, role.id)
    ctx = ToolContext(
        db=db, configuration=configuration, client_id=uuid.UUID(two_clients["a"])
    )
    result = gateway.execute(ctx, "read_document", {"document_id": str(document_id)})
    assert result["error"]["code"] == "tenant_violation"


def test_client_a_cannot_access_client_b_tasks(client, client_user, two_clients, db):
    task_id = _task(db, uuid.UUID(two_clients["b"]), "Another tenant's task")
    db.flush()
    response = client.get(f"/api/v1/tasks/{task_id}", headers=client_user["headers"])
    # Refused either by permission or by the tenant check; never returned.
    assert response.status_code in {403, 404}
    assert response.json()["success"] is False


def test_cross_client_relationships_are_rejected(client, founder_headers, two_clients):
    """An engagement created under client A's path can never belong to client B."""
    response = client.post(
        f"/api/v1/clients/{two_clients['a']}/engagements",
        headers=founder_headers,
        json={"name": "Cross", "status": "active", "client_id": two_clients["b"]},
    )
    if response.status_code == 201:
        assert response.json()["client_id"] == two_clients["a"]
    else:
        assert response.status_code in {404, 409, 422}


def test_unauthorized_tenant_changes_are_rejected(client, client_user, two_clients):
    """A client user cannot create work inside another tenant."""
    response = client.post(
        "/api/v1/tasks",
        headers=client_user["headers"],
        json={
            "client_id": two_clients["b"],
            "task_type": "bank_reconciliation",
            "title": "Task for another tenant",
        },
    )
    assert response.status_code in {403, 404}
    assert response.json()["success"] is False


def test_tenant_context_is_not_leaked_through_connection_pooling(
    client, client_user, two_clients, runtime_engine
):
    """Sequential callers reuse pooled connections; each must carry its own scope."""
    for _ in range(3):
        response = client.get("/api/v1/clients", headers=client_user["headers"])
        assert [row["id"] for row in response.json()] == [two_clients["a"]]

    # The same pooled connection, used twice with different scopes, must not carry
    # the first scope into the second read.
    with runtime_engine.connect() as connection:
        connection.execute(
            text("SELECT set_config('app.tenant_id', :t, true)"), {"t": two_clients["a"]}
        )
        first = {
            str(row.id)
            for row in connection.execute(text("SELECT id FROM core.clients")).fetchall()
        }
        connection.rollback()
        connection.execute(
            text("SELECT set_config('app.tenant_id', :t, true)"), {"t": two_clients["b"]}
        )
        second = {
            str(row.id)
            for row in connection.execute(text("SELECT id FROM core.clients")).fetchall()
        }
        connection.rollback()
    assert two_clients["a"] in first and two_clients["b"] not in first
    assert two_clients["b"] in second and two_clients["a"] not in second
