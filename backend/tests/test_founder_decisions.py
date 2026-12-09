"""The founder's decision set of 2026-12-09, proven by running.

Each test below is one acceptance case he named. They assert what the system
does, not what it says it does.
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text

from app.modules.documents import scanning

SIX_VALUES = {
    "staged",
    "mapping_required",
    "ready_for_promotion",
    "promoted",
    "rejected",
    "cancelled",
}
PDF = b"%PDF-1.4\n% founder decision fixtures\n%%EOF\n"


def _draft(client, headers, client_id, **overrides) -> dict:
    payload = {
        "transaction_type": "bank_fee",
        "transaction_date": "2026-11-30",
        "reference_number": f"TX-{uuid.uuid4().hex[:6]}",
        "description": "Bank charges for November",
        "amount": "1250.7500",
        "currency": "EGP",
    }
    payload.update(overrides)
    response = client.post(
        f"/api/v1/clients/{client_id}/transaction-drafts", headers=headers, json=payload
    )
    assert response.status_code == 201, response.text
    return response.json()


def _uploaded(client, headers, client_id) -> dict:
    started = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        json={
            "client_id": client_id,
            "file_name": "statement.pdf",
            "mime_type": "application/pdf",
            "file_size": len(PDF),
            "document_code": f"DOC-{uuid.uuid4().hex[:6]}",
            "document_type": "bank_statement",
            "classification": "financial",
        },
    )
    assert started.status_code == 201, started.text
    body = started.json()
    stored = client.put(body["upload"]["url"], content=PDF)
    assert stored.status_code == 200, stored.text
    detail = client.get(f"/api/v1/documents/{body['document']['id']}", headers=headers)
    assert detail.status_code == 200, detail.text
    return detail.json()


def _clean_scanner(monkeypatch, verdict="clean"):
    monkeypatch.setattr(
        scanning,
        "configured_scanner",
        lambda: (lambda content: scanning.ScanResult(verdict=verdict, engine="stand-in")),
    )


# 1 ------------------------------------------------------------------------
def test_no_prepared_transaction_can_have_an_empty_status(client, founder_headers, two_clients):
    draft = _draft(client, founder_headers, two_clients["a"])
    assert draft["transaction_status"] == "staged"


def test_the_column_is_not_null_and_its_default_is_staged(db):
    column = db.execute(
        text(
            "SELECT is_nullable, column_default FROM information_schema.columns "
            "WHERE table_schema = 'finance' AND table_name = 'transaction_staging' "
            "AND column_name = 'transaction_status'"
        )
    ).one()
    assert column[0] == "NO"
    assert "staged" in (column[1] or "")


# 2 ------------------------------------------------------------------------
def test_the_status_check_constraint_allows_exactly_the_six_values(db):
    definition = db.execute(
        text(
            "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
            "WHERE conname = 'ck_transaction_staging_status'"
        )
    ).scalar_one()
    for value in SIX_VALUES:
        assert f"'{value}'" in definition
    assert "'posted'" not in definition


def test_the_database_refuses_a_posted_transaction_status(client, founder_headers, two_clients, db):
    draft = _draft(client, founder_headers, two_clients["a"])
    with pytest.raises(Exception):
        db.execute(
            text(
                "UPDATE finance.transaction_staging SET transaction_status = 'posted' "
                "WHERE id = :id"
            ),
            {"id": draft["id"]},
        )
        db.flush()
    db.rollback()


# 3 ------------------------------------------------------------------------
def test_a_report_is_released_but_never_recorded_as_sent(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    run = client.post(
        f"/api/v1/clients/{client_id}/reporting-runs",
        headers=founder_headers,
        json={"reporting_period": "2026-11-01", "report_type": "management_accounts"},
    )
    assert run.status_code == 201, run.text
    run_id = run.json()["id"]
    assert run.json()["publication_status"] == "draft"

    submitted = client.post(
        f"/api/v1/reporting-runs/{run_id}/submit-review", headers=founder_headers
    )
    assert submitted.status_code == 200, submitted.text
    validated = client.post(
        f"/api/v1/reporting-runs/{run_id}/validate",
        headers=founder_headers,
        json={"status": "validated"},
    )
    assert validated.status_code == 200, validated.text

    created = client.post(
        "/api/v1/approvals",
        headers=founder_headers,
        json={
            "activity": "Report release",
            "approval_type": "founder",
            "requested_action": "report.release",
            "target_type": "reporting_run",
            "target_id": run_id,
        },
    )
    assert created.status_code == 201, created.text
    decided = client.post(
        f"/api/v1/approvals/{created.json()['id']}/decide",
        headers=second_founder_headers,
        json={"decision": "approved"},
    )
    assert decided.status_code == 200, decided.text

    released = client.post(
        f"/api/v1/reporting-runs/{run_id}/release",
        headers=founder_headers,
        json={"approval_request_id": created.json()["id"]},
    )
    assert released.status_code == 200, released.text
    body = released.json()
    assert body["publication_status"] == "released"
    assert body["review_status"] == "validated"
    # Issued inside the system is not delivered to the client: nothing here
    # claims the client received it.
    for field in ("sent", "delivered", "sent_at", "delivery_status"):
        assert field not in body


# 4 ------------------------------------------------------------------------
def test_an_unscanned_file_cannot_be_processed(client, founder_headers, two_clients):
    document = _uploaded(client, founder_headers, two_clients["a"])
    assert document["processing_status"] == "pending_scan"
    refused = client.post(
        f"/api/v1/documents/{document['id']}/extract", headers=founder_headers, json={}
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"
    assert "scanned-clean" in refused.json()["error"]["message"]


def test_scanning_fails_closed_when_no_scanner_is_provisioned(
    client, founder_headers, two_clients
):
    document = _uploaded(client, founder_headers, two_clients["a"])
    refused = client.post(
        f"/api/v1/documents/{document['id']}/scan", headers=founder_headers
    )
    assert refused.status_code == 503, refused.text
    assert refused.json()["error"]["code"] == "SCANNER_UNAVAILABLE"
    detail = client.get(f"/api/v1/documents/{document['id']}", headers=founder_headers)
    assert detail.json()["processing_status"] == "pending_scan"


def test_a_clean_scan_lets_the_file_be_processed(client, founder_headers, two_clients, monkeypatch):
    _clean_scanner(monkeypatch)
    document = _uploaded(client, founder_headers, two_clients["a"])
    scanned = client.post(f"/api/v1/documents/{document['id']}/scan", headers=founder_headers)
    assert scanned.status_code == 200, scanned.text
    assert scanned.json()["processing_status"] == "clean"
    queued = client.post(
        f"/api/v1/documents/{document['id']}/extract", headers=founder_headers, json={}
    )
    assert queued.status_code == 201, queued.text


def test_a_quarantined_file_is_kept_and_never_processed(
    client, founder_headers, two_clients, monkeypatch
):
    _clean_scanner(monkeypatch, verdict="quarantined")
    document = _uploaded(client, founder_headers, two_clients["a"])
    scanned = client.post(f"/api/v1/documents/{document['id']}/scan", headers=founder_headers)
    assert scanned.status_code == 200, scanned.text
    assert scanned.json()["processing_status"] == "quarantined"

    refused = client.post(
        f"/api/v1/documents/{document['id']}/extract", headers=founder_headers, json={}
    )
    assert refused.status_code == 409, refused.text
    kept = client.get(f"/api/v1/documents/{document['id']}", headers=founder_headers)
    assert kept.status_code == 200
    assert kept.json()["storage_key"] is not None
    again = client.post(f"/api/v1/documents/{document['id']}/scan", headers=founder_headers)
    assert again.status_code == 409, again.text


# 5 ------------------------------------------------------------------------
def test_a_creator_cannot_approve_their_own_entry(client, founder_headers, two_clients):
    draft = _draft(client, founder_headers, two_clients["a"])
    created = client.post(
        "/api/v1/approvals",
        headers=founder_headers,
        json={
            "activity": "Journal posting",
            "approval_type": "founder",
            "requested_action": "journal.promote",
            "target_type": "transaction_staging",
            "target_id": draft["id"],
        },
    )
    assert created.status_code == 201, created.text
    refused = client.post(
        f"/api/v1/approvals/{created.json()['id']}/decide",
        headers=founder_headers,
        json={"decision": "approved"},
    )
    assert refused.status_code == 403, refused.text
    assert "own approval" in refused.json()["error"]["message"]
