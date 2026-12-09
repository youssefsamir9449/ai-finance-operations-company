"""Prepared transactions and the evidence link (TIS-001 Part 21 F).

Two claims: "Transaction drafts can be created" and "Journal drafts are linked
to evidence". A draft is a prepared row, never a posted entry, and the evidence
behind a journal line has to be a document of the same client.
"""
from __future__ import annotations

import uuid

import pytest


def _document(client, headers, client_id, name="statement.pdf") -> dict:
    response = client.post(
        f"/api/v1/clients/{client_id}/documents",
        headers=headers,
        json={
            "document_code": f"DOC-{uuid.uuid4().hex[:6]}",
            "document_type": "bank_statement",
            "file_name": name,
            "mime_type": "application/pdf",
            "file_size": 2048,
            "classification": "financial",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _draft(client, headers, client_id, **overrides) -> dict:
    payload = {
        "transaction_type": "bank_fee",
        "transaction_date": "2026-11-30",
        "accounting_period": "2026-11-01",
        "reference_number": f"TX-{uuid.uuid4().hex[:6]}",
        "description": "Bank charges for November",
        "amount": "1250.7500",
        "currency": "EGP",
        "proposed_account_code": "6100",
    }
    payload.update(overrides)
    response = client.post(
        f"/api/v1/clients/{client_id}/transaction-drafts", headers=headers, json=payload
    )
    assert response.status_code == 201, response.text
    return response.json()


def _journal(client, headers, client_id, lines) -> dict:
    response = client.post(
        f"/api/v1/clients/{client_id}/journal-drafts",
        headers=headers,
        json={
            "journal_reference": f"JE-{uuid.uuid4().hex[:6]}",
            "journal_date": "2026-11-30",
            "currency": "EGP",
            "description": "November accrual",
            "lines": lines,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


# ---------------------------------------------------------------------------
# Transaction drafts
# ---------------------------------------------------------------------------


def test_a_transaction_draft_is_created_and_stays_a_draft(client, founder_headers, two_clients):
    client_id = two_clients["a"]
    draft = _draft(client, founder_headers, client_id)

    assert draft["client_id"] == client_id
    assert draft["amount"] == "1250.7500"
    assert draft["currency"] == "EGP"
    assert draft["transaction_date"] == "2026-11-30"
    assert draft["transaction_status"] == "staged"
    assert draft["document_id"] is None

    listed = client.get(
        f"/api/v1/clients/{client_id}/transaction-drafts", headers=founder_headers
    )
    assert listed.status_code == 200, listed.text
    assert [row["id"] for row in listed.json()] == [draft["id"]]

    fetched = client.get(f"/api/v1/transaction-drafts/{draft['id']}", headers=founder_headers)
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["reference_number"] == draft["reference_number"]


def test_a_draft_cannot_point_at_another_clients_document(client, founder_headers, two_clients):
    other_document = _document(client, founder_headers, two_clients["b"])
    refused = client.post(
        f"/api/v1/clients/{two_clients['a']}/transaction-drafts",
        headers=founder_headers,
        json={
            "transaction_type": "bank_fee",
            "amount": "10.0000",
            "currency": "EGP",
            "document_id": other_document["id"],
        },
    )
    assert refused.status_code == 404, refused.text
    assert refused.json()["error"]["code"] == "NOT_FOUND"


def test_a_draft_amount_must_be_positive(client, founder_headers, two_clients):
    for amount in ("0", "-5.0000"):
        refused = client.post(
            f"/api/v1/clients/{two_clients['a']}/transaction-drafts",
            headers=founder_headers,
            json={"transaction_type": "bank_fee", "amount": amount, "currency": "EGP"},
        )
        assert refused.status_code == 422, (amount, refused.text)


def test_a_draft_currency_is_three_letters(client, founder_headers, two_clients):
    refused = client.post(
        f"/api/v1/clients/{two_clients['a']}/transaction-drafts",
        headers=founder_headers,
        json={"transaction_type": "bank_fee", "amount": "10.0000", "currency": "EG"},
    )
    assert refused.status_code == 422, refused.text


def test_transaction_drafts_are_tenant_scoped(client, founder_headers, client_user, two_clients):
    draft = _draft(client, founder_headers, two_clients["b"])

    hidden = client.get(f"/api/v1/transaction-drafts/{draft['id']}", headers=client_user["headers"])
    assert hidden.status_code == 404, hidden.text

    hidden_list = client.get(
        f"/api/v1/clients/{two_clients['b']}/transaction-drafts", headers=client_user["headers"]
    )
    assert hidden_list.status_code == 404, hidden_list.text

    own = client.get(
        f"/api/v1/clients/{two_clients['a']}/transaction-drafts", headers=client_user["headers"]
    )
    assert own.status_code == 200, own.text


def test_a_portal_user_reads_drafts_but_does_not_prepare_them(
    client, founder_headers, client_user, two_clients
):
    refused = client.post(
        f"/api/v1/clients/{two_clients['a']}/transaction-drafts",
        headers=client_user["headers"],
        json={"transaction_type": "bank_fee", "amount": "10.0000", "currency": "EGP"},
    )
    assert refused.status_code == 403, refused.text
    assert refused.json()["error"]["code"] == "PERMISSION_DENIED"


def test_evidence_is_attached_to_a_draft_after_creation(client, founder_headers, two_clients):
    client_id = two_clients["a"]
    draft = _draft(client, founder_headers, client_id)
    document = _document(client, founder_headers, client_id)

    linked = client.post(
        f"/api/v1/transaction-drafts/{draft['id']}/evidence",
        headers=founder_headers,
        json={"document_id": document["id"]},
    )
    assert linked.status_code == 200, linked.text
    assert linked.json()["document_id"] == document["id"]

    other_document = _document(client, founder_headers, two_clients["b"])
    refused = client.post(
        f"/api/v1/transaction-drafts/{draft['id']}/evidence",
        headers=founder_headers,
        json={"document_id": other_document["id"]},
    )
    assert refused.status_code == 404, refused.text

    missing = client.post(
        f"/api/v1/transaction-drafts/{draft['id']}/evidence",
        headers=founder_headers,
        json={"document_id": str(uuid.uuid4())},
    )
    assert missing.status_code == 404, missing.text

    unknown_draft = client.post(
        f"/api/v1/transaction-drafts/{uuid.uuid4()}/evidence",
        headers=founder_headers,
        json={"document_id": document["id"]},
    )
    assert unknown_draft.status_code == 404, unknown_draft.text

    unchanged = client.get(f"/api/v1/transaction-drafts/{draft['id']}", headers=founder_headers)
    assert unchanged.json()["document_id"] == document["id"]


# ---------------------------------------------------------------------------
# Journal drafts are linked to evidence
# ---------------------------------------------------------------------------


def test_a_journal_line_carries_its_evidence(client, founder_headers, two_clients):
    client_id = two_clients["a"]
    document = _document(client, founder_headers, client_id)
    draft = _journal(
        client,
        founder_headers,
        client_id,
        [
            {"account_code": "6100", "debit_amount": "1250.0000", "currency": "EGP",
             "source_reference": document["id"]},
            {"account_code": "2100", "credit_amount": "1250.0000", "currency": "EGP"},
        ],
    )

    evidence = client.get(
        f"/api/v1/journal-drafts/{draft['id']}/evidence", headers=founder_headers
    )
    assert evidence.status_code == 200, evidence.text
    rows = evidence.json()
    assert len(rows) == 2
    assert rows[0]["document"]["id"] == document["id"]
    assert rows[0]["document"]["file_name"] == "statement.pdf"
    assert rows[1]["document"] is None

    second = _document(client, founder_headers, client_id, name="invoice.pdf")
    linked = client.post(
        f"/api/v1/journal-drafts/{draft['id']}/lines/{rows[1]['line_id']}/evidence",
        headers=founder_headers,
        json={"document_id": second["id"]},
    )
    assert linked.status_code == 200, linked.text
    assert linked.json()["source_reference"] == second["id"]

    after = client.get(
        f"/api/v1/journal-drafts/{draft['id']}/evidence", headers=founder_headers
    ).json()
    assert [row["document"]["file_name"] for row in after] == ["statement.pdf", "invoice.pdf"]


def test_a_journal_line_cannot_reference_another_clients_document(client, founder_headers, two_clients):
    other_document = _document(client, founder_headers, two_clients["b"])
    refused = client.post(
        f"/api/v1/clients/{two_clients['a']}/journal-drafts",
        headers=founder_headers,
        json={
            "journal_reference": f"JE-{uuid.uuid4().hex[:6]}",
            "currency": "EGP",
            "lines": [
                {"account_code": "6100", "debit_amount": "10.0000",
                 "source_reference": other_document["id"]},
                {"account_code": "2100", "credit_amount": "10.0000"},
            ],
        },
    )
    assert refused.status_code == 404, refused.text

    client_id = two_clients["a"]
    draft = _journal(
        client,
        founder_headers,
        client_id,
        [
            {"account_code": "6100", "debit_amount": "10.0000"},
            {"account_code": "2100", "credit_amount": "10.0000"},
        ],
    )
    lines = client.get(f"/api/v1/journal-drafts/{draft['id']}", headers=founder_headers).json()["lines"]
    refused_link = client.post(
        f"/api/v1/journal-drafts/{draft['id']}/lines/{lines[0]['id']}/evidence",
        headers=founder_headers,
        json={"document_id": other_document["id"]},
    )
    assert refused_link.status_code == 404, refused_link.text


def test_evidence_must_belong_to_the_named_draft(client, founder_headers, two_clients):
    client_id = two_clients["a"]
    document = _document(client, founder_headers, client_id)
    first = _journal(
        client, founder_headers, client_id,
        [{"account_code": "6100", "debit_amount": "10.0000"},
         {"account_code": "2100", "credit_amount": "10.0000"}],
    )
    second = _journal(
        client, founder_headers, client_id,
        [{"account_code": "6100", "debit_amount": "20.0000"},
         {"account_code": "2100", "credit_amount": "20.0000"}],
    )
    first_lines = client.get(f"/api/v1/journal-drafts/{first['id']}", headers=founder_headers).json()["lines"]

    refused = client.post(
        f"/api/v1/journal-drafts/{second['id']}/lines/{first_lines[0]['id']}/evidence",
        headers=founder_headers,
        json={"document_id": document["id"]},
    )
    assert refused.status_code == 404, refused.text


def test_journal_evidence_is_tenant_scoped(client, founder_headers, client_user, two_clients):
    draft = _journal(
        client, founder_headers, two_clients["b"],
        [{"account_code": "6100", "debit_amount": "10.0000"},
         {"account_code": "2100", "credit_amount": "10.0000"}],
    )
    hidden = client.get(
        f"/api/v1/journal-drafts/{draft['id']}/evidence", headers=client_user["headers"]
    )
    assert hidden.status_code == 404, hidden.text
