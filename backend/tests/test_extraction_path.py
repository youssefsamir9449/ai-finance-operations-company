"""The extraction path: a document becomes prepared transactions, or nothing.

Founder decision 2026-12-09. What these tests prove is everything around the
model: the extractor sits behind a provider, a document with no stored content is
refused, a batch with one incomplete row is refused whole so no partial write
happens, the extraction records which model produced it, and nothing here
proposes an account -- that is FO-05's job and FO-05's refusals.

What they do not prove: the live model call. No OpenAI key exists, so the only
provider used here is the stub, and every row written through it says so.
"""
from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

import pytest

from app.modules.documents import scanning
from app.modules.finance import extraction
from app.modules.finance.extraction import ExtractedTransaction, StubExtractionProvider

PDF = b"%PDF-1.4\nsynthetic statement for the extraction test\n%%EOF\n"


def _new_client(client, headers) -> str:
    suffix = uuid.uuid4().hex[:6]
    created = client.post(
        "/api/v1/clients",
        headers=headers,
        json={
            "client_code": f"EXT-{suffix}",
            "legal_name": f"Extraction Client {suffix}",
            "data_classification": "synthetic",
        },
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def _document(client, headers, client_id, *, upload=True) -> str:
    started = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        json={
            "client_id": client_id,
            "file_name": "statement.pdf",
            "mime_type": "application/pdf",
            "file_size": len(PDF),
            "document_type": "bank_statement",
            "classification": "financial",
        },
    )
    assert started.status_code == 201, started.text
    document_id = started.json()["document"]["id"]
    if upload:
        stored = client.put(started.json()["upload"]["url"], content=PDF)
        assert stored.status_code == 200, stored.text
    return document_id


@pytest.fixture(autouse=True)
def clean_scanner(monkeypatch):
    monkeypatch.setattr(
        scanning,
        "configured_scanner",
        lambda: (lambda content: scanning.ScanResult(verdict="clean", engine="stand-in")),
    )


@pytest.fixture()
def provider(monkeypatch):
    def install(transactions):
        stub = StubExtractionProvider(transactions)
        monkeypatch.setattr(extraction, "build_provider", lambda settings=None: stub)
        return stub

    return install


def _statement_rows():
    return [
        ExtractedTransaction(
            amount=Decimal("1250.7500"),
            transaction_date=date(2026, 11, 30),
            description="monthly account maintenance fee",
            transaction_type="bank_fee",
            currency="EGP",
            reference_number="STMT-1",
        ),
        ExtractedTransaction(
            amount=Decimal("480.0000"),
            transaction_date=date(2026, 11, 30),
            description="transfer to savings",
            transaction_type="transfer",
            currency="EGP",
            reference_number="STMT-2",
        ),
    ]


def test_a_document_becomes_prepared_transactions_with_their_provenance(
    client, founder_headers, provider
):
    client_id = _new_client(client, founder_headers)
    document_id = _document(client, founder_headers, client_id)
    provider(_statement_rows())

    ran = client.post(
        f"/api/v1/documents/{document_id}/extract-transactions", headers=founder_headers
    )
    assert ran.status_code == 201, ran.text
    body = ran.json()
    assert len(body["drafts"]) == 2
    assert body["source"] == "stub:v0"

    for draft_id in body["drafts"]:
        draft = client.get(f"/api/v1/transaction-drafts/{draft_id}", headers=founder_headers)
        assert draft.status_code == 200, draft.text
        row = draft.json()
        assert row["document_id"] == document_id
        # The draft names the extraction that produced it, not only the document,
        # so the review path can say which reading a figure came from.
        assert row["extraction_id"] == body["extraction_id"]
        assert row["amount"] is not None
        # The extraction states what the document said and proposes nothing.
        assert row["proposed_account_code"] is None

    listed = client.get(f"/api/v1/documents/{document_id}/extractions", headers=founder_headers)
    assert listed.status_code == 200, listed.text
    record = listed.json()[0]
    assert record["extraction_model"] == "stub:v0"
    assert len(record["extracted_fields"]["transactions"]) == 2
    assert record["extracted_fields"]["evidence"]["stub"] is True


def test_a_batch_with_one_incomplete_row_is_refused_whole(
    client, founder_headers, provider
):
    client_id = _new_client(client, founder_headers)
    document_id = _document(client, founder_headers, client_id)
    provider(
        [
            _statement_rows()[0],
            ExtractedTransaction(amount=None, transaction_date=date(2026, 11, 30)),
        ]
    )

    refused = client.post(
        f"/api/v1/documents/{document_id}/extract-transactions", headers=founder_headers
    )
    assert refused.status_code == 422, refused.text
    assert "incomplete" in refused.json()["error"]["message"]

    # Nothing was written: no extraction row, and no draft for this client.
    listed = client.get(f"/api/v1/documents/{document_id}/extractions", headers=founder_headers)
    assert listed.json() == []
    drafts = client.get(
        f"/api/v1/clients/{client_id}/transaction-drafts", headers=founder_headers
    )
    assert drafts.json() == []


def test_a_document_with_no_stored_content_has_nothing_to_extract(
    client, founder_headers, provider
):
    client_id = _new_client(client, founder_headers)
    document_id = _document(client, founder_headers, client_id, upload=False)
    provider(_statement_rows())

    refused = client.post(
        f"/api/v1/documents/{document_id}/extract-transactions", headers=founder_headers
    )
    assert refused.status_code == 422, refused.text
    assert "no stored content" in refused.json()["error"]["message"]


def test_no_provider_configured_extracts_nothing(client, founder_headers, monkeypatch):
    monkeypatch.setattr(extraction, "build_provider", lambda settings=None: None)
    client_id = _new_client(client, founder_headers)
    document_id = _document(client, founder_headers, client_id)

    refused = client.post(
        f"/api/v1/documents/{document_id}/extract-transactions", headers=founder_headers
    )
    assert refused.status_code == 422, refused.text
    assert "no extraction provider" in refused.json()["error"]["message"]
    listed = client.get(f"/api/v1/documents/{document_id}/extractions", headers=founder_headers)
    assert listed.json() == []


def test_a_stub_extraction_is_recorded_as_a_stub(client, founder_headers, provider, admin_session):
    from sqlalchemy import text

    from app.core.database import apply_scope

    client_id = _new_client(client, founder_headers)
    document_id = _document(client, founder_headers, client_id)
    provider(_statement_rows())
    client.post(f"/api/v1/documents/{document_id}/extract-transactions", headers=founder_headers)

    apply_scope(admin_session, None, True)
    payload = admin_session.execute(
        text(
            "SELECT event_payload FROM audit.audit_events WHERE entity_id = :id "
            "AND event_type = 'document.extraction_materialised'"
        ),
        {"id": str(document_id)},
    ).scalar_one()
    assert payload["stub"] is True
    assert payload["source"] == "stub:v0"
    assert len(payload["drafts"]) == 2


def test_a_draft_keyed_by_hand_has_no_extraction_reference(client, founder_headers):
    """The column is nullable on purpose: no extraction existed, so none is invented."""
    client_id = _new_client(client, founder_headers)
    created = client.post(
        f"/api/v1/clients/{client_id}/transaction-drafts",
        headers=founder_headers,
        json={"transaction_type": "bank_fee", "amount": "10.0000", "currency": "EGP"},
    )
    assert created.status_code == 201, created.text
    assert created.json()["extraction_id"] is None
