"""TIS-001 Part 6.10 document verbs, exercised against the running API.

The claim: an upload is initiated and its bytes arrive through a short-lived
ticket; a document can be listed, retrieved, extraction requested, validated,
and its versions read; and content only ever leaves the backend through a
short-lived authorized link. Each refusal path below is real - the token is
signed, expires, and is bound to one document and one purpose.
"""
from __future__ import annotations

import hashlib
import uuid

import pytest

from app.core.config import settings
from app.modules.documents import scanning

PDF = b"%PDF-1.4\nsynthetic statement for the test suite\n%%EOF\n"


def _new_client(client, founder_headers) -> str:
    suffix = uuid.uuid4().hex[:6]
    response = client.post(
        "/api/v1/clients",
        headers=founder_headers,
        json={
            "client_code": f"DOC-{suffix}",
            "legal_name": f"Document Client {suffix}",
            "data_classification": "synthetic",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest.fixture()
def doc_clients(client, founder_headers):
    return {"a": _new_client(client, founder_headers), "b": _new_client(client, founder_headers)}


@pytest.fixture(autouse=True)
def clean_scanner(monkeypatch):
    """A stand-in scanner that clears every file, so these tests can get past
    the scan gate. The gate itself is tested in test_founder_decisions.py."""
    monkeypatch.setattr(
        scanning,
        "configured_scanner",
        lambda: (lambda content: scanning.ScanResult(verdict="clean", engine="stand-in")),
    )


def _scan(client, headers, document_id) -> None:
    scanned = client.post(f"/api/v1/documents/{document_id}/scan", headers=headers)
    assert scanned.status_code == 200, scanned.text
    assert scanned.json()["processing_status"] == "clean"


def _tampered(token: str) -> str:
    """A ticket that differs from the real one, always.

    The old version replaced the last two characters with "ff". The signature is
    hex, so one ticket in 256 already ended in "ff": the "tampered" link was the
    real link, the upload succeeded, and the refusal assertion failed once every
    few hundred runs. Flipping the last character cannot collide.
    """
    return token[:-1] + ("0" if token[-1] != "0" else "1")


def _initiate(client, headers, client_id, *, name="statement.pdf", checksum=None, **extra) -> dict:
    body = {
        "client_id": client_id,
        "file_name": name,
        "mime_type": "application/pdf",
        "file_size": len(PDF),
        "document_code": f"DOC-{uuid.uuid4().hex[:6]}",
        "document_type": "bank_statement",
        "classification": "financial",
    }
    if checksum is not None:
        body["checksum_sha256"] = checksum
    body.update(extra)
    response = client.post("/api/v1/documents/upload", headers=headers, json=body)
    assert response.status_code == 201, response.text
    return response.json()


def _uploaded(client, headers, client_id) -> dict:
    started = _initiate(client, headers, client_id)
    stored = client.put(started["upload"]["url"], content=PDF)
    assert stored.status_code == 200, stored.text
    _scan(client, headers, started["document"]["id"])
    return started["document"]


def test_an_upload_is_initiated_and_then_completed_through_the_ticket(
    client, founder_headers, doc_clients
):
    started = _initiate(client, founder_headers, doc_clients["a"])
    document = started["document"]
    ticket = started["upload"]

    assert document["processing_status"] == "awaiting_upload"
    assert document["storage_key"] is None
    assert ticket["method"] == "PUT"
    assert ticket["purpose"] == "upload"
    assert "token=" in ticket["url"]
    assert ticket["expires_at"]

    stored = client.put(ticket["url"], content=PDF)
    assert stored.status_code == 200, stored.text
    body = stored.json()
    assert body["file_size"] == len(PDF)
    assert body["checksum_sha256"] == hashlib.sha256(PDF).hexdigest()
    assert body["version_number"] == 1

    detail = client.get(f"/api/v1/documents/{document['id']}", headers=founder_headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["processing_status"] == "pending_scan"
    assert detail.json()["storage_key"].startswith("local://")
    assert detail.json()["checksum_sha256"] == hashlib.sha256(PDF).hexdigest()

    versions = client.get(
        f"/api/v1/documents/{document['id']}/versions", headers=founder_headers
    )
    assert versions.status_code == 200, versions.text
    assert [row["version_number"] for row in versions.json()] == [1]
    assert versions.json()[0]["checksum_sha256"] == hashlib.sha256(PDF).hexdigest()


def test_an_upload_ticket_cannot_be_replayed_for_another_document(
    client, founder_headers, doc_clients
):
    first = _initiate(client, founder_headers, doc_clients["a"])
    second = _initiate(client, founder_headers, doc_clients["a"], name="other.pdf")
    token = first["upload"]["url"].split("token=")[1].split("&")[0]

    refused = client.put(
        f"/api/v1/documents/{second['document']['id']}/content?token={token}", content=PDF
    )
    assert refused.status_code == 401, refused.text
    assert refused.json()["error"]["code"] == "UNAUTHORIZED"


def test_an_upload_with_no_token_or_a_tampered_one_is_refused(client, founder_headers, doc_clients):
    started = _initiate(client, founder_headers, doc_clients["a"])
    document_id = started["document"]["id"]
    token = started["upload"]["url"].split("token=")[1].split("&")[0]

    missing = client.put(f"/api/v1/documents/{document_id}/content", content=PDF)
    assert missing.status_code == 422, missing.text

    tampered = client.put(
        f"/api/v1/documents/{document_id}/content?token={_tampered(token)}", content=PDF
    )
    assert tampered.status_code == 401, tampered.text

    detail = client.get(f"/api/v1/documents/{document_id}", headers=founder_headers).json()
    assert detail["processing_status"] == "awaiting_upload"


def test_the_tampered_ticket_always_differs_from_the_real_one():
    """The collision that made the refusal test flake: a signature ending in ff."""
    assert _tampered("1700000000.1234.abcff") != "1700000000.1234.abcff"
    assert _tampered("1700000000.1234.abc00") != "1700000000.1234.abc00"
    assert _tampered("1700000000.1234.abcff").endswith("0")


def test_an_expired_upload_ticket_is_refused(client, founder_headers, doc_clients, monkeypatch):
    started = _initiate(client, founder_headers, doc_clients["a"])
    monkeypatch.setattr(settings, "document_url_ttl_minutes", 0)
    late = _initiate(client, founder_headers, doc_clients["a"], name="late.pdf")
    refused = client.put(late["upload"]["url"], content=PDF)
    assert refused.status_code == 401, refused.text
    assert "expired" in refused.json()["error"]["message"]
    assert started["document"]["processing_status"] == "awaiting_upload"


def test_content_must_match_the_checksum_given_at_the_start(client, founder_headers, doc_clients):
    started = _initiate(
        client, founder_headers, doc_clients["a"], checksum=hashlib.sha256(b"something else").hexdigest()
    )
    refused = client.put(started["upload"]["url"], content=PDF)
    assert refused.status_code == 422, refused.text
    assert refused.json()["error"]["code"] == "VALIDATION_FAILED"

    detail = client.get(
        f"/api/v1/documents/{started['document']['id']}", headers=founder_headers
    ).json()
    assert detail["processing_status"] == "awaiting_upload"
    assert detail["storage_key"] is None


def test_an_empty_upload_is_refused(client, founder_headers, doc_clients):
    started = _initiate(client, founder_headers, doc_clients["a"])
    refused = client.put(started["upload"]["url"], content=b"")
    assert refused.status_code == 422, refused.text


def test_documents_are_listed_and_scoped(client, founder_headers, client_user, doc_clients):
    document = _uploaded(client, founder_headers, doc_clients["a"])

    listed = client.get("/api/v1/documents", headers=founder_headers)
    assert listed.status_code == 200, listed.text
    assert document["id"] in [row["id"] for row in listed.json()]

    filtered = client.get(
        f"/api/v1/documents?client_id={doc_clients['a']}", headers=founder_headers
    )
    assert [row["id"] for row in filtered.json()] == [document["id"]]

    own = client.get("/api/v1/documents", headers=client_user["headers"])
    assert own.status_code == 200, own.text
    assert document["id"] not in [row["id"] for row in own.json()]

    hidden = client.get(
        f"/api/v1/documents/{document['id']}", headers=client_user["headers"]
    )
    assert hidden.status_code == 404, hidden.text


def test_content_leaves_only_through_a_short_lived_link(client, founder_headers, doc_clients):
    document = _uploaded(client, founder_headers, doc_clients["a"])

    issued = client.post(
        f"/api/v1/documents/{document['id']}/download-url", headers=founder_headers
    )
    assert issued.status_code == 200, issued.text
    ticket = issued.json()
    assert ticket["method"] == "GET"
    assert ticket["purpose"] == "download"

    fetched = client.get(ticket["url"])
    assert fetched.status_code == 200, fetched.text
    assert fetched._response.content == PDF

    bare = client.get(f"/api/v1/documents/{document['id']}/content")
    assert bare.status_code == 422, bare.text


def test_a_download_link_cannot_be_used_to_upload(client, founder_headers, doc_clients):
    document = _uploaded(client, founder_headers, doc_clients["a"])
    ticket = client.post(
        f"/api/v1/documents/{document['id']}/download-url", headers=founder_headers
    ).json()
    token = ticket["url"].split("token=")[1].split("&")[0]

    refused = client.put(
        f"/api/v1/documents/{document['id']}/content?token={token}", content=PDF
    )
    assert refused.status_code == 401, refused.text


def test_a_download_link_needs_content_to_exist(client, founder_headers, doc_clients):
    started = _initiate(client, founder_headers, doc_clients["a"])
    refused = client.post(
        f"/api/v1/documents/{started['document']['id']}/download-url", headers=founder_headers
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"


def test_another_tenants_download_link_cannot_be_minted(client, founder_headers, client_user, doc_clients):
    document = _uploaded(client, founder_headers, doc_clients["b"])
    refused = client.post(
        f"/api/v1/documents/{document['id']}/download-url", headers=client_user["headers"]
    )
    assert refused.status_code == 404, refused.text


def test_extraction_is_queued_only_for_content_that_exists(client, founder_headers, doc_clients):
    started = _initiate(client, founder_headers, doc_clients["a"])
    document_id = started["document"]["id"]

    refused = client.post(
        f"/api/v1/documents/{document_id}/extract", headers=founder_headers, json={}
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"
    assert "upload the file first" in refused.json()["error"]["message"]

    client.put(started["upload"]["url"], content=PDF)
    _scan(client, founder_headers, document_id)
    requested = client.post(
        f"/api/v1/documents/{document_id}/extract",
        headers=founder_headers,
        json={"extraction_model": "extraction-model-v1"},
    )
    assert requested.status_code == 201, requested.text
    assert requested.json()["validation_status"] == "pending"
    assert requested.json()["extraction_model"] == "extraction-model-v1"

    detail = client.get(f"/api/v1/documents/{document_id}", headers=founder_headers).json()
    assert detail["processing_status"] == "extraction_requested"

    duplicate = client.post(
        f"/api/v1/documents/{document_id}/extract", headers=founder_headers, json={}
    )
    assert duplicate.status_code == 409, duplicate.text
    assert duplicate.json()["error"]["code"] == "CONFLICT"


def test_validation_records_the_decision_once(client, founder_headers, doc_clients):
    document = _uploaded(client, founder_headers, doc_clients["a"])
    document_id = document["id"]

    nothing = client.post(
        f"/api/v1/documents/{document_id}/validate",
        headers=founder_headers,
        json={"decision": "validated"},
    )
    assert nothing.status_code == 409, nothing.text
    assert "no extraction to validate" in nothing.json()["error"]["message"]

    extraction = client.post(
        f"/api/v1/documents/{document_id}/extract", headers=founder_headers, json={}
    ).json()
    validated = client.post(
        f"/api/v1/documents/{document_id}/validate",
        headers=founder_headers,
        json={"decision": "validated", "reason": "tie-out checked"},
    )
    assert validated.status_code == 200, validated.text
    assert validated.json()["processing_status"] == "validated"
    assert validated.json()["extraction"]["validation_status"] == "validated"
    assert validated.json()["extraction"]["id"] == extraction["id"]

    again = client.post(
        f"/api/v1/documents/{document_id}/validate",
        headers=founder_headers,
        json={"decision": "rejected"},
    )
    assert again.status_code == 409, again.text
    assert "already validated" in again.json()["error"]["message"]


def test_rejection_is_recorded_on_the_document(client, founder_headers, doc_clients):
    document = _uploaded(client, founder_headers, doc_clients["a"])
    client.post(f"/api/v1/documents/{document['id']}/extract", headers=founder_headers, json={})
    rejected = client.post(
        f"/api/v1/documents/{document['id']}/validate",
        headers=founder_headers,
        json={"decision": "rejected", "reason": "illegible scan"},
    )
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["processing_status"] == "extraction_rejected"
    detail = client.get(f"/api/v1/documents/{document['id']}", headers=founder_headers).json()
    assert detail["processing_status"] == "extraction_rejected"


def test_validation_must_name_an_extraction_of_that_document(client, founder_headers, doc_clients):
    first = _uploaded(client, founder_headers, doc_clients["a"])
    second = _uploaded(client, founder_headers, doc_clients["a"])
    extraction = client.post(
        f"/api/v1/documents/{first['id']}/extract", headers=founder_headers, json={}
    ).json()

    refused = client.post(
        f"/api/v1/documents/{second['id']}/validate",
        headers=founder_headers,
        json={"decision": "validated", "extraction_id": extraction["id"]},
    )
    assert refused.status_code == 404, refused.text


def test_a_portal_user_reads_documents_but_does_not_extract_them(
    client, founder_headers, client_user, two_clients
):
    """A client owner reads their documents; extraction and validation are the
    agency's controlled work."""
    document = _uploaded(client, founder_headers, two_clients["a"])
    readable = client.get(f"/api/v1/documents/{document['id']}", headers=client_user["headers"])
    assert readable.status_code == 200, readable.text

    refused = client.post(
        f"/api/v1/documents/{document['id']}/extract", headers=client_user["headers"], json={}
    )
    assert refused.status_code == 403, refused.text
    assert refused.json()["error"]["code"] == "PERMISSION_DENIED"
