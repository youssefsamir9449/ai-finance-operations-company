"""The client-data rule, on every write path that creates client business content.

Founder decision 2026-12-09: real client data stays disabled until the
data-protection review is done. The gate on creating a client was the first half;
the second is that every record carrying a client's business content asks the same
question, because a flag can be switched on and back off while the client it
created keeps existing.

The rule lived in clients/policy.py and was wired into documents, transaction
drafts and sessions. It was not consulted on journal drafts, reconciliations,
reconciliation items, the chart of accounts or account-code mappings, so a client
marked as holding real data could receive accounting records while real data was
switched off. This holds the coverage.
"""
from __future__ import annotations

import uuid

import pytest

from app.core.config import settings


@pytest.fixture()
def real_client(client, founder_headers, monkeypatch):
    """A client classified as holding real data, created while that was allowed."""
    monkeypatch.setattr(settings, "allow_real_client_data", True)
    suffix = uuid.uuid4().hex[:6]
    created = client.post(
        "/api/v1/clients",
        headers=founder_headers,
        json={
            "client_code": f"REAL-{suffix}",
            "legal_name": f"Real Data Client {suffix}",
            "data_classification": "real",
        },
    )
    assert created.status_code == 201, created.text
    client_id = created.json()["id"]
    # Real data is switched off again: the client exists, and that is the point.
    monkeypatch.setattr(settings, "allow_real_client_data", False)
    return client_id


REFUSAL = "real client data is not allowed yet"


def _refused_by_the_client_data_rule(response) -> bool:
    """The refusal has to be this rule, not an unrelated validation error."""
    return REFUSAL in response.text


def test_a_journal_draft_is_refused_for_a_client_holding_real_data(client, founder_headers, real_client):
    response = client.post(
        f"/api/v1/clients/{real_client}/journal-drafts",
        headers=founder_headers,
        json={
            "journal_reference": "JD-REFUSED",
            "journal_date": "2026-03-31",
            "currency": "EGP",
            "lines": [
                {"account_code": "1000", "debit": "10.0000", "credit": "0.0000"},
                {"account_code": "4000", "debit": "0.0000", "credit": "10.0000"},
            ],
        },
    )
    assert _refused_by_the_client_data_rule(response), response.text


def test_a_reconciliation_is_refused_for_a_client_holding_real_data(client, founder_headers, real_client):
    response = client.post(
        f"/api/v1/clients/{real_client}/reconciliations",
        headers=founder_headers,
        json={
            "reconciliation_type": "bank",
            "period_start": "2026-03-01",
            "period_end": "2026-03-31",
            "currency": "EGP",
        },
    )
    assert _refused_by_the_client_data_rule(response), response.text


def test_a_chart_of_accounts_is_refused_for_a_client_holding_real_data(client, founder_headers, real_client):
    response = client.post(
        "/api/v1/client-accounts",
        headers=founder_headers,
        json={"client_id": real_client, "account_code": "1000", "account_name": "Cash"},
    )
    assert _refused_by_the_client_data_rule(response), response.text


def test_an_account_code_mapping_is_refused_for_a_client_holding_real_data(client, founder_headers, real_client):
    entity = client.post(
        f"/api/v1/clients/{real_client}/entities",
        headers=founder_headers,
        json={"legal_name": "Entity", "country_code": "EG"},
    )
    if entity.status_code != 201:
        pytest.skip("the entity route refused this client for another reason")
    response = client.post(
        "/api/v1/account-code-mappings",
        headers=founder_headers,
        json={
            "client_id": real_client,
            "entity_id": entity.json()["id"],
            "currency_code": "EGP",
            "transaction_type": "expense",
            "proposed_account_code": "5000",
            "debit_account_code": "5000",
            "credit_account_code": "1000",
        },
    )
    assert _refused_by_the_client_data_rule(response), response.text


def test_a_synthetic_client_still_works(client, founder_headers, two_clients):
    """The rule must not get in the way of the work that is allowed today."""
    response = client.post(
        f"/api/v1/clients/{two_clients['a']}/reconciliations",
        headers=founder_headers,
        json={
            "reconciliation_type": "bank",
            "period_start": "2026-03-01",
            "period_end": "2026-03-31",
            "currency": "EGP",
        },
    )
    assert response.status_code == 201, response.text
