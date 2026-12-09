"""The finance and document logic DBI-001 states, through the API.

Part 12 and 17.3: journal totals are the sum of the lines and the draft must
balance, checked by the backend inside the transaction. Part 17.2: a line may
not carry a debit and a credit at once. Part 17.1: a version or a reconciliation
item cannot point at a parent from another client. TIS-001 Part 22 F: a
reconciliation keeps its unmatched items.
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.modules.documents.models import DocumentVersion
from app.modules.finance.models import ReconciliationItem


def _client(client, headers, label: str) -> str:
    suffix = uuid.uuid4().hex[:6]
    response = client.post(
        "/api/v1/clients",
        headers=headers,
        json={"client_code": f"FN-{label}-{suffix}", "legal_name": f"Finance {label} {suffix}",
              "data_classification": "synthetic"},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest.fixture()
def finance_clients(client, founder_headers):
    return {
        "a": _client(client, founder_headers, "a"),
        "b": _client(client, founder_headers, "b"),
    }


def _document(client, headers, client_id: str) -> dict:
    response = client.post(
        f"/api/v1/clients/{client_id}/documents",
        headers=headers,
        json={
            "document_code": f"DOC-{uuid.uuid4().hex[:6]}",
            "document_type": "bank_statement",
            "file_name": "statement.pdf",
            "mime_type": "application/pdf",
            "file_size": 2048,
            "storage_key": "s3://acos/statement.pdf",
            "checksum_sha256": "a" * 64,
            "classification": "financial",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_document_versions_and_extraction(client, founder_headers, finance_clients):
    document = _document(client, founder_headers, finance_clients["a"])
    assert document["processing_status"] == "received"
    assert document["checksum_sha256"] == "a" * 64

    for _ in range(2):
        version = client.post(
            f"/api/v1/documents/{document['id']}/versions",
            headers=founder_headers,
            json={"storage_key": "s3://acos/statement-v2.pdf", "checksum_sha256": "b" * 64},
        )
        assert version.status_code == 201, version.text

    versions = client.get(
        f"/api/v1/documents/{document['id']}/versions", headers=founder_headers
    )
    assert [row["version_number"] for row in versions.json()] == [1, 2]

    extraction = client.post(
        f"/api/v1/documents/{document['id']}/extractions",
        headers=founder_headers,
        json={
            "extraction_model": "statement-v1",
            "extracted_fields": {"closing_balance": "1000.00"},
            "confidence_summary": {"mean": 0.93},
            "validation_status": "validated",
        },
    )
    assert extraction.status_code == 201, extraction.text
    assert extraction.json()["validation_status"] == "validated"

    listed = client.get(
        f"/api/v1/documents/{document['id']}/extractions", headers=founder_headers
    )
    assert len(listed.json()) == 1


def test_document_version_cannot_cross_clients(client, founder_headers, finance_clients, db):
    document = _document(client, founder_headers, finance_clients["a"])

    db.add(
        DocumentVersion(
            client_id=uuid.UUID(finance_clients["b"]),
            document_id=uuid.UUID(document["id"]),
            version_number=99,
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_journal_totals_are_the_sum_of_the_lines(client, founder_headers, finance_clients):
    response = client.post(
        f"/api/v1/clients/{finance_clients['a']}/journal-drafts",
        headers=founder_headers,
        json={
            "journal_reference": f"JE-{uuid.uuid4().hex[:6]}",
            "journal_date": "2026-03-31",
            "accounting_period": "2026-03-01",
            "currency": "EGP",
            "lines": [
                {"account_code": "1000", "debit_amount": "250.0000"},
                {"account_code": "4000", "credit_amount": "250.0000"},
            ],
        },
    )
    assert response.status_code == 201, response.text
    draft = response.json()
    assert draft["total_debits"] == "250.0000"
    assert draft["total_credits"] == "250.0000"
    assert draft["journal_status"] == "draft"
    assert [line["line_number"] for line in draft["lines"]] == [1, 2]

    listed = client.get(
        f"/api/v1/clients/{finance_clients['a']}/journal-drafts", headers=founder_headers
    )
    assert [row["id"] for row in listed.json()] == [draft["id"]]


def test_unbalanced_journal_draft_is_refused(client, founder_headers, finance_clients):
    response = client.post(
        f"/api/v1/clients/{finance_clients['a']}/journal-drafts",
        headers=founder_headers,
        json={
            "journal_reference": "JE-UNBALANCED",
            "currency": "EGP",
            "lines": [
                {"account_code": "1000", "debit_amount": "250.0000"},
                {"account_code": "4000", "credit_amount": "200.0000"},
            ],
        },
    )
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "RULE_VIOLATION"

    listed = client.get(
        f"/api/v1/clients/{finance_clients['a']}/journal-drafts", headers=founder_headers
    )
    assert listed.json() == []


def test_journal_line_cannot_carry_a_debit_and_a_credit(client, founder_headers, finance_clients):
    response = client.post(
        f"/api/v1/clients/{finance_clients['a']}/journal-drafts",
        headers=founder_headers,
        json={
            "journal_reference": "JE-BOTH-SIDES",
            "currency": "EGP",
            "lines": [
                {"account_code": "1000", "debit_amount": "10.0000", "credit_amount": "10.0000"},
                {"account_code": "4000", "credit_amount": "10.0000"},
                {"account_code": "5000", "debit_amount": "10.0000"},
            ],
        },
    )
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "RULE_VIOLATION"
    assert response.json()["error"]["details"]["account_code"] == "1000"


def test_reconciliation_keeps_unmatched_items_and_computes_the_difference(
    client, founder_headers, finance_clients
):
    created = client.post(
        f"/api/v1/clients/{finance_clients['a']}/reconciliations",
        headers=founder_headers,
        json={
            "reconciliation_type": "bank",
            "account_reference": "BANK-001",
            "period_start": "2026-03-01",
            "period_end": "2026-03-31",
            "source_balance": "1000.0000",
            "book_balance": "950.0000",
            "currency": "EGP",
        },
    )
    assert created.status_code == 201, created.text
    run = created.json()

    for status, amount in (("matched", "50.0000"), ("unmatched", "50.0000")):
        item = client.post(
            f"/api/v1/reconciliations/{run['id']}/items",
            headers=founder_headers,
            json={
                "source_transaction_reference": f"ST-{uuid.uuid4().hex[:6]}",
                "amount": amount,
                "match_status": status,
                "match_reason": "amount and reference agree" if status == "matched" else "no ledger entry",
            },
        )
        assert item.status_code == 201, item.text

    completed = client.post(
        f"/api/v1/reconciliations/{run['id']}/complete", headers=founder_headers
    )
    assert completed.status_code == 200, completed.text
    body = completed.json()
    assert body["status"] == "completed"
    assert body["difference"] == "50.0000"
    assert body["completed_at"] is not None
    assert sorted(item["match_status"] for item in body["items"]) == ["matched", "unmatched"]


def test_reconciliation_item_cannot_cross_clients(client, founder_headers, finance_clients, db):
    created = client.post(
        f"/api/v1/clients/{finance_clients['a']}/reconciliations",
        headers=founder_headers,
        json={"reconciliation_type": "bank", "currency": "EGP"},
    )
    run_id = created.json()["id"]

    db.add(
        ReconciliationItem(
            client_id=uuid.UUID(finance_clients["b"]),
            reconciliation_run_id=uuid.UUID(run_id),
            match_status="unmatched",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()
