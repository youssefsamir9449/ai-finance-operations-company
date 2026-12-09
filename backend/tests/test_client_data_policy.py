"""The client-data rule applies to what hangs off a client, not only to the client.

Founder decision 2026-12-09: real client data stays disabled until the Egyptian
data-protection review is done, enforced in backend services rather than only in
the UI. The gate on creating a client record was the first half. These tests cover
the second half: a client that exists with a non-synthetic classification cannot
gain documents, transaction drafts or sessions while real data is off.

The way such a client comes to exist is the case worth testing: the flag was on
when it was created, and it is off now. Refusing only at creation would leave that
client fully usable.
"""
from __future__ import annotations

import uuid

import pytest

from app.core.config import settings
from app.modules.clients.policy import client_may_hold_business_data, SYNTHETIC

PDF = b"%PDF-1.4\nsynthetic statement for the policy test\n%%EOF\n"


def _real_client(client, headers, monkeypatch) -> str:
    """A client created while real data was allowed, then the flag goes back off."""
    suffix = uuid.uuid4().hex[:6]
    monkeypatch.setattr(settings, "allow_real_client_data", True, raising=False)
    created = client.post(
        "/api/v1/clients",
        headers=headers,
        json={
            "client_code": f"REAL-{suffix}",
            "legal_name": f"Real Data Client {suffix}",
            "data_classification": "confidential",
        },
    )
    assert created.status_code == 201, created.text
    monkeypatch.setattr(settings, "allow_real_client_data", False, raising=False)
    return created.json()["id"]


def _synthetic_client(client, headers) -> str:
    suffix = uuid.uuid4().hex[:6]
    created = client.post(
        "/api/v1/clients",
        headers=headers,
        json={
            "client_code": f"SYN-{suffix}",
            "legal_name": f"Synthetic Client {suffix}",
            "data_classification": "synthetic",
        },
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def test_a_document_cannot_be_attached_to_a_client_that_may_not_hold_real_data(
    client, founder_headers, monkeypatch
):
    client_id = _real_client(client, founder_headers, monkeypatch)

    refused = client.post(
        "/api/v1/documents/upload",
        headers=founder_headers,
        json={
            "client_id": client_id,
            "file_name": "statement.pdf",
            "mime_type": "application/pdf",
            "file_size": len(PDF),
        },
    )
    assert refused.status_code == 409, refused.text
    assert "real client data is not allowed" in refused.json()["error"]["message"]


def test_a_transaction_draft_cannot_be_attached_to_such_a_client(
    client, founder_headers, monkeypatch
):
    client_id = _real_client(client, founder_headers, monkeypatch)

    refused = client.post(
        f"/api/v1/clients/{client_id}/transaction-drafts",
        headers=founder_headers,
        json={"transaction_type": "bank_fee", "amount": "10.0000", "currency": "EGP"},
    )
    assert refused.status_code == 409, refused.text
    assert "real client data is not allowed" in refused.json()["error"]["message"]


def test_an_agent_session_cannot_be_attached_to_such_a_client(
    client, founder_headers, monkeypatch
):
    client_id = _real_client(client, founder_headers, monkeypatch)
    role = client.get("/api/v1/agents?q=FO-05", headers=founder_headers).json()[0]

    refused = client.post(
        "/api/v1/agent-sessions",
        headers=founder_headers,
        json={"agent_role_id": role["id"], "client_id": client_id},
    )
    assert refused.status_code == 409, refused.text
    assert "real client data is not allowed" in refused.json()["error"]["message"]


def test_a_synthetic_client_can_still_hold_all_of_them(client, founder_headers):
    client_id = _synthetic_client(client, founder_headers)

    document = client.post(
        "/api/v1/documents/upload",
        headers=founder_headers,
        json={
            "client_id": client_id,
            "file_name": "statement.pdf",
            "mime_type": "application/pdf",
            "file_size": len(PDF),
        },
    )
    assert document.status_code == 201, document.text

    draft = client.post(
        f"/api/v1/clients/{client_id}/transaction-drafts",
        headers=founder_headers,
        json={"transaction_type": "bank_fee", "amount": "10.0000", "currency": "EGP"},
    )
    assert draft.status_code == 201, draft.text

    role = client.get("/api/v1/agents?q=FO-05", headers=founder_headers).json()[0]
    session = client.post(
        "/api/v1/agent-sessions",
        headers=founder_headers,
        json={"agent_role_id": role["id"], "client_id": client_id},
    )
    assert session.status_code == 201, session.text


def test_turning_real_data_on_allows_an_existing_client_to_be_used(
    client, founder_headers, monkeypatch
):
    client_id = _real_client(client, founder_headers, monkeypatch)
    monkeypatch.setattr(settings, "allow_real_client_data", True, raising=False)

    draft = client.post(
        f"/api/v1/clients/{client_id}/transaction-drafts",
        headers=founder_headers,
        json={"transaction_type": "bank_fee", "amount": "10.0000", "currency": "EGP"},
    )
    assert draft.status_code == 201, draft.text


def test_the_rule_itself_reads_the_classification_and_the_flag():
    class Row:
        def __init__(self, classification):
            self.data_classification = classification

    assert client_may_hold_business_data(Row(SYNTHETIC), allow_real=False) is True
    assert client_may_hold_business_data(Row("confidential"), allow_real=False) is False
    assert client_may_hold_business_data(Row(None), allow_real=False) is False
    assert client_may_hold_business_data(Row("confidential"), allow_real=True) is True
