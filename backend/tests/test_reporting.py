"""Reporting: review and delivery states, and verifiable posting confirmations.

TIS-001 Part 21 F states two claims this module has to earn:

* "Reports have review and delivery states" - a new report is a draft, is sent
  for review, is validated or rejected, and is only released after validation
  and behind an approved approval request. Validated is not approval;
* "Posting confirmations are verifiable" - a journal draft's confirmation is a
  hash over the draft as stored, so it can be recomputed and compared later.

Every refusal path is exercised against the running API.
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone

import pytest

HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _run(client, headers, client_id, **overrides) -> dict:
    payload = {
        "report_type": "management_accounts",
        "reporting_period": "2026-11-30",
        "reporting_currency": "USD",
    }
    payload.update(overrides)
    response = client.post(
        f"/api/v1/clients/{client_id}/reporting-runs", headers=headers, json=payload
    )
    assert response.status_code == 201, response.text
    return response.json()


def _submit(client, headers, run_id) -> None:
    response = client.post(f"/api/v1/reporting-runs/{run_id}/submit-review", headers=headers)
    assert response.status_code == 200, response.text


def _validate(client, headers, run_id, status="validated") -> None:
    response = client.post(
        f"/api/v1/reporting-runs/{run_id}/validate", headers=headers, json={"status": status}
    )
    assert response.status_code == 200, response.text


def _reviewed(client, headers, client_id, **overrides) -> dict:
    run = _run(client, headers, client_id, **overrides)
    _submit(client, headers, run["id"])
    _validate(client, headers, run["id"])
    return run


def _request(client, headers, *, target_type, target_id, tenant_id=None,
             activity="Report release", requested_action="reporting.release") -> str:
    body = {
        "activity": activity,
        "approval_type": "client" if tenant_id else "founder",
        "requested_action": requested_action,
        "target_type": target_type,
        "target_id": str(target_id),
    }
    if tenant_id:
        body["tenant_id"] = tenant_id
    response = client.post("/api/v1/approvals", headers=headers, json=body)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _decide(client, headers, request_id, decision="approved") -> None:
    response = client.post(
        f"/api/v1/approvals/{request_id}/decide", headers=headers, json={"decision": decision}
    )
    assert response.status_code == 200, response.text


def _approved(client, founder_headers, second_founder_headers, **kwargs) -> str:
    request_id = _request(client, founder_headers, **kwargs)
    _decide(client, second_founder_headers, request_id)
    return request_id


def _draft(client, headers, client_id, reference="JE-2026-11-001") -> dict:
    response = client.post(
        f"/api/v1/clients/{client_id}/journal-drafts",
        headers=headers,
        json={
            "journal_reference": reference,
            "journal_date": "2026-11-30",
            "currency": "USD",
            "description": "Accrual for November",
            "lines": [
                {"account_code": "6100", "debit_amount": "1250.0000", "currency": "USD"},
                {"account_code": "2100", "credit_amount": "1250.0000", "currency": "USD"},
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


# ---------------------------------------------------------------------------
# Review and delivery states
# ---------------------------------------------------------------------------


def test_a_new_report_is_a_draft_in_both_fields(client, founder_headers, two_clients):
    client_id = two_clients["a"]
    run = _run(client, founder_headers, client_id)

    assert run["review_status"] == "draft"
    assert run["publication_status"] == "draft"
    assert run["released_at"] is None
    assert run["report_type"] == "management_accounts"
    assert run["reporting_period"] == "2026-11-30"
    assert run["reporting_currency"] == "USD"

    listed = client.get(
        f"/api/v1/clients/{client_id}/reporting-runs", headers=founder_headers
    )
    assert listed.status_code == 200, listed.text
    assert run["id"] in [row["id"] for row in listed.json()]


def test_a_report_goes_draft_then_review_then_validated(client, founder_headers, two_clients):
    run = _run(client, founder_headers, two_clients["a"])

    submitted = client.post(
        f"/api/v1/reporting-runs/{run['id']}/submit-review", headers=founder_headers
    )
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["review_status"] == "pending_review"
    assert submitted.json()["publication_status"] == "draft"

    validated = client.post(
        f"/api/v1/reporting-runs/{run['id']}/validate",
        headers=founder_headers,
        json={"status": "validated", "reason": "tie-out reviewed"},
    )
    assert validated.status_code == 200, validated.text
    assert validated.json()["review_status"] == "validated"
    assert validated.json()["publication_status"] == "draft"


def test_a_report_that_was_never_sent_for_review_cannot_be_validated(
    client, founder_headers, two_clients
):
    run = _run(client, founder_headers, two_clients["a"])
    refused = client.post(
        f"/api/v1/reporting-runs/{run['id']}/validate",
        headers=founder_headers,
        json={"status": "validated"},
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"
    assert "sent for review" in refused.json()["error"]["message"]


def test_sending_for_review_twice_is_refused(client, founder_headers, two_clients):
    run = _run(client, founder_headers, two_clients["a"])
    _submit(client, founder_headers, run["id"])
    again = client.post(
        f"/api/v1/reporting-runs/{run['id']}/submit-review", headers=founder_headers
    )
    assert again.status_code == 409, again.text
    assert "awaiting review" in again.json()["error"]["message"]


def test_a_rejected_report_stays_unreleasable_until_it_is_re_reviewed(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    run = _run(client, founder_headers, client_id)
    _submit(client, founder_headers, run["id"])
    _validate(client, founder_headers, run["id"], status="rejected")

    request_id = _approved(
        client, founder_headers, second_founder_headers,
        target_type="reporting_run", target_id=run["id"],
    )
    refused = client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": request_id},
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"
    assert "not validated" in refused.json()["error"]["message"]

    _submit(client, founder_headers, run["id"])
    _validate(client, founder_headers, run["id"])
    released = client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": request_id},
    )
    assert released.status_code == 200, released.text
    assert released.json()["publication_status"] == "released"


def test_release_is_refused_before_the_report_is_validated(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    run = _run(client, founder_headers, client_id)
    request_id = _approved(
        client, founder_headers, second_founder_headers,
        target_type="reporting_run", target_id=run["id"],
    )

    refused = client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": request_id},
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"
    message = refused.json()["error"]["message"]
    # The message has to say what validated means, not just that it is missing.
    assert "technical and quality review" in message
    assert "not final approval" in message

    detail = client.get(f"/api/v1/reporting-runs/{run['id']}", headers=founder_headers).json()
    assert detail["publication_status"] == "draft"

    _submit(client, founder_headers, run["id"])
    _validate(client, founder_headers, run["id"])

    released = client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": request_id},
    )
    assert released.status_code == 200, released.text
    assert released.json()["publication_status"] == "released"
    assert released.json()["released_at"] is not None
    assert released.json()["review_status"] == "validated"


def test_release_is_refused_without_an_approved_request(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    run = _reviewed(client, founder_headers, client_id)

    pending = _request(
        client, founder_headers,
        target_type="reporting_run", target_id=run["id"],
    )
    refused = client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": pending},
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "APPROVAL_REQUIRED"
    assert "pending" in refused.json()["error"]["message"]
    assert "not final approval" in refused.json()["error"]["message"]

    rejected = _request(
        client, founder_headers,
        target_type="reporting_run", target_id=run["id"],
    )
    _decide(client, second_founder_headers, rejected, decision="rejected")
    refused = client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": rejected},
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "APPROVAL_REQUIRED"
    assert "rejected" in refused.json()["error"]["message"]

    missing = client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": str(uuid.uuid4())},
    )
    assert missing.status_code == 404, missing.text

    detail = client.get(f"/api/v1/reporting-runs/{run['id']}", headers=founder_headers).json()
    assert detail["publication_status"] == "draft"


def test_a_client_approval_decided_by_the_client_authorizes_the_release(
    client, founder_headers, client_user, two_clients
):
    """The release stays the agency's action; the client's own approver decides a
    client-type approval."""
    client_id = two_clients["a"]
    run = _reviewed(client, founder_headers, client_id)
    request_id = _request(
        client, founder_headers,
        target_type="reporting_run", target_id=run["id"], tenant_id=client_id,
    )
    decided = client.post(
        f"/api/v1/approvals/{request_id}/decide",
        headers=client_user["headers"],
        json={"decision": "approved", "decision_reason": "signed off by the client CFO"},
    )
    assert decided.status_code == 200, decided.text

    released = client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": request_id},
    )
    assert released.status_code == 200, released.text
    assert released.json()["publication_status"] == "released"


def test_an_approval_for_another_report_cannot_release_this_one(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    first = _reviewed(client, founder_headers, client_id)
    second = _reviewed(client, founder_headers, client_id, report_type="vat_return")

    wrong_request = _approved(
        client, founder_headers, second_founder_headers,
        target_type="reporting_run", target_id=first["id"],
    )
    refused = client.post(
        f"/api/v1/reporting-runs/{second['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": wrong_request},
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"
    assert "does not cover" in refused.json()["error"]["message"]


def test_an_expired_approval_cannot_release(
    client, founder_headers, second_founder_headers, two_clients, db
):
    from sqlalchemy import select

    from app.core.database import apply_scope
    from app.modules.approvals.models import ApprovalRequest

    client_id = two_clients["a"]
    run = _reviewed(client, founder_headers, client_id)
    request_id = _approved(
        client, founder_headers, second_founder_headers,
        target_type="reporting_run", target_id=run["id"],
    )

    apply_scope(db, None, True)
    request = db.execute(
        select(ApprovalRequest).where(ApprovalRequest.id == uuid.UUID(request_id))
    ).scalar_one()
    request.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db.commit()
    apply_scope(db, None, True)
    db.expire_all()

    refused = client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": request_id},
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "APPROVAL_REQUIRED"
    assert "expired" in refused.json()["error"]["message"]


def test_a_released_report_cannot_be_sent_back_or_released_twice(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    run = _reviewed(client, founder_headers, client_id)
    request_id = _approved(
        client, founder_headers, second_founder_headers,
        target_type="reporting_run", target_id=run["id"],
    )
    client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": request_id},
    )

    back = client.post(
        f"/api/v1/reporting-runs/{run['id']}/validate",
        headers=founder_headers,
        json={"status": "rejected"},
    )
    assert back.status_code == 409, back.text
    assert back.json()["error"]["code"] == "CONFLICT"
    assert "released" in back.json()["error"]["message"]

    review_again = client.post(
        f"/api/v1/reporting-runs/{run['id']}/submit-review", headers=founder_headers
    )
    assert review_again.status_code == 409, review_again.text

    twice = client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=founder_headers,
        json={"approval_request_id": request_id},
    )
    assert twice.status_code == 409, twice.text
    assert "already been released" in twice.json()["error"]["message"]


def test_review_status_must_be_one_of_the_two_review_outcomes(client, founder_headers, two_clients):
    run = _run(client, founder_headers, two_clients["a"])
    bad = client.post(
        f"/api/v1/reporting-runs/{run['id']}/validate",
        headers=founder_headers,
        json={"status": "approved_for_release"},
    )
    assert bad.status_code == 422, bad.text


def test_unknown_report_is_not_found(client, founder_headers):
    missing = client.get(f"/api/v1/reporting-runs/{uuid.uuid4()}", headers=founder_headers)
    assert missing.status_code == 404, missing.text
    refused = client.post(
        f"/api/v1/reporting-runs/{uuid.uuid4()}/validate",
        headers=founder_headers,
        json={"status": "validated"},
    )
    assert refused.status_code == 404, refused.text
    unreviewable = client.post(
        f"/api/v1/reporting-runs/{uuid.uuid4()}/submit-review", headers=founder_headers
    )
    assert unreviewable.status_code == 404, unreviewable.text


def test_another_tenants_report_is_not_visible(client, founder_headers, client_user, two_clients):
    run = _run(client, founder_headers, two_clients["b"])

    hidden = client.get(f"/api/v1/reporting-runs/{run['id']}", headers=client_user["headers"])
    assert hidden.status_code == 404, hidden.text

    hidden_list = client.get(
        f"/api/v1/clients/{two_clients['b']}/reporting-runs", headers=client_user["headers"]
    )
    assert hidden_list.status_code == 404, hidden_list.text

    own_list = client.get(
        f"/api/v1/clients/{two_clients['a']}/reporting-runs", headers=client_user["headers"]
    )
    assert own_list.status_code == 200, own_list.text


def test_a_portal_user_cannot_create_or_release_reports(client, founder_headers, client_user, two_clients):
    """A client portal user reads reports; preparing and releasing them is the
    agency's controlled work."""
    refused = client.post(
        f"/api/v1/clients/{two_clients['a']}/reporting-runs",
        headers=client_user["headers"],
        json={"report_type": "management_accounts"},
    )
    assert refused.status_code == 403, refused.text
    assert refused.json()["error"]["code"] == "PERMISSION_DENIED"

    run = _run(client, founder_headers, two_clients["a"])
    refused_release = client.post(
        f"/api/v1/reporting-runs/{run['id']}/release",
        headers=client_user["headers"],
        json={"approval_request_id": str(uuid.uuid4())},
    )
    assert refused_release.status_code == 403, refused_release.text


# ---------------------------------------------------------------------------
# Posting confirmations are verifiable
# ---------------------------------------------------------------------------


def test_a_posting_confirmation_is_a_stable_hash_over_the_draft(client, founder_headers, two_clients):
    draft = _draft(client, founder_headers, two_clients["a"])
    first = client.get(
        f"/api/v1/journal-drafts/{draft['id']}/posting-confirmation", headers=founder_headers
    )
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["posted"] is False
    assert body["external_posting_id"] is None
    assert HEX64.match(body["confirmation_hash"]), body["confirmation_hash"]

    again = client.get(
        f"/api/v1/journal-drafts/{draft['id']}/posting-confirmation", headers=founder_headers
    )
    assert again.json()["confirmation_hash"] == body["confirmation_hash"]

    other = _draft(client, founder_headers, two_clients["a"], reference="JE-2026-11-002")
    different = client.get(
        f"/api/v1/journal-drafts/{other['id']}/posting-confirmation", headers=founder_headers
    )
    assert different.json()["confirmation_hash"] != body["confirmation_hash"]


def test_posting_requires_an_approved_request_for_that_draft(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    draft = _draft(client, founder_headers, client_id)
    other = _draft(client, founder_headers, client_id, reference="JE-2026-11-003")

    pending = _request(
        client, founder_headers,
        target_type="journal_draft", target_id=draft["id"],
        activity="Journal posting", requested_action="journal.post",
    )
    refused = client.post(
        f"/api/v1/journal-drafts/{draft['id']}/posting-confirmation",
        headers=founder_headers,
        json={"external_posting_id": "ERP-POST-1", "approval_request_id": pending},
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "APPROVAL_REQUIRED"

    wrong_target = _approved(
        client, founder_headers, second_founder_headers,
        target_type="journal_draft", target_id=other["id"],
        activity="Journal posting", requested_action="journal.post",
    )
    refused = client.post(
        f"/api/v1/journal-drafts/{draft['id']}/posting-confirmation",
        headers=founder_headers,
        json={"external_posting_id": "ERP-POST-1", "approval_request_id": wrong_target},
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"

    unchanged = client.get(
        f"/api/v1/journal-drafts/{draft['id']}/posting-confirmation", headers=founder_headers
    ).json()
    assert unchanged["posted"] is False


def test_posting_is_recorded_and_stays_verifiable(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    draft = _draft(client, founder_headers, client_id)
    before = client.get(
        f"/api/v1/journal-drafts/{draft['id']}/posting-confirmation", headers=founder_headers
    ).json()

    request_id = _approved(
        client, founder_headers, second_founder_headers,
        target_type="journal_draft", target_id=draft["id"],
        activity="Journal posting", requested_action="journal.post",
    )
    recorded = client.post(
        f"/api/v1/journal-drafts/{draft['id']}/posting-confirmation",
        headers=founder_headers,
        json={"external_posting_id": "ERP-POST-77", "approval_request_id": request_id},
    )
    assert recorded.status_code == 200, recorded.text
    body = recorded.json()
    assert body["posted"] is True
    assert body["external_posting_id"] == "ERP-POST-77"
    assert body["journal_status"] == "posted"
    # The hash covers the accounting content, so recording the posting does not
    # move it: a confirmation kept before the posting still verifies after it.
    assert body["confirmation_hash"] == before["confirmation_hash"]

    recheck = client.get(
        f"/api/v1/journal-drafts/{draft['id']}/posting-confirmation", headers=founder_headers
    ).json()
    assert recheck["confirmation_hash"] == body["confirmation_hash"]
    assert recheck["posted"] is True

    conflicting = client.post(
        f"/api/v1/journal-drafts/{draft['id']}/posting-confirmation",
        headers=founder_headers,
        json={"external_posting_id": "ERP-POST-78", "approval_request_id": request_id},
    )
    assert conflicting.status_code == 409, conflicting.text
    assert conflicting.json()["error"]["code"] == "CONFLICT"


def test_a_posting_confirmation_for_another_tenants_draft_is_not_visible(
    client, founder_headers, client_user, two_clients
):
    draft = _draft(client, founder_headers, two_clients["b"])
    hidden = client.get(
        f"/api/v1/journal-drafts/{draft['id']}/posting-confirmation", headers=client_user["headers"]
    )
    assert hidden.status_code == 404, hidden.text

    missing = client.get(
        f"/api/v1/journal-drafts/{uuid.uuid4()}/posting-confirmation", headers=founder_headers
    )
    assert missing.status_code == 404, missing.text


# ---------------------------------------------------------------------------
# The two column names never reach the API
# ---------------------------------------------------------------------------

COLUMN_NAMES = ("validation_status", "release_status")


def _keys(node, found: set[str]) -> set[str]:
    """Every dictionary key anywhere in a response body."""
    if isinstance(node, dict):
        for key, value in node.items():
            found.add(key)
            _keys(value, found)
    elif isinstance(node, list):
        for item in node:
            _keys(item, found)
    return found


def test_no_reporting_response_exposes_the_database_column_names(
    client, founder_headers, second_founder_headers, two_clients
):
    """The API speaks review_status and publication_status only.

    The database keeps the build pack's names; the translation happens in one
    model. This test walks the real bodies of every reporting endpoint and fails
    if either column name appears anywhere in them.
    """
    client_id = two_clients["a"]
    bodies = []

    created = client.post(
        f"/api/v1/clients/{client_id}/reporting-runs",
        headers=founder_headers,
        json={"report_type": "management_accounts", "reporting_currency": "USD"},
    )
    assert created.status_code == 201, created.text
    bodies.append(created.json())
    run_id = created.json()["id"]

    bodies.append(
        client.get(f"/api/v1/clients/{client_id}/reporting-runs", headers=founder_headers).json()
    )
    bodies.append(client.get(f"/api/v1/reporting-runs/{run_id}", headers=founder_headers).json())
    bodies.append(
        client.post(f"/api/v1/reporting-runs/{run_id}/submit-review", headers=founder_headers).json()
    )
    bodies.append(
        client.post(
            f"/api/v1/reporting-runs/{run_id}/validate",
            headers=founder_headers,
            json={"status": "validated"},
        ).json()
    )
    request_id = _approved(
        client, founder_headers, second_founder_headers,
        target_type="reporting_run", target_id=run_id,
    )
    bodies.append(
        client.post(
            f"/api/v1/reporting-runs/{run_id}/release",
            headers=founder_headers,
            json={"approval_request_id": request_id},
        ).json()
    )
    # A refusal body carries the same vocabulary as a success body.
    bodies.append(
        client.post(
            f"/api/v1/reporting-runs/{run_id}/validate",
            headers=founder_headers,
            json={"status": "rejected"},
        ).json()
    )

    for index, body in enumerate(bodies):
        keys = _keys(body, set())
        assert not (keys & set(COLUMN_NAMES)), f"a raw column name leaked: {keys & set(COLUMN_NAMES)}"
        if index < len(bodies) - 1:
            # Every successful body carries the two API fields.
            assert "review_status" in keys and "publication_status" in keys


def test_the_published_contract_uses_the_api_names_only(client):
    """The OpenAPI schema is the contract: it must not carry the column names."""
    schema = client.get("/openapi.json").json()
    component = schema["components"]["schemas"]["ReportingRunOut"]
    properties = set(component["properties"])
    assert properties & set(COLUMN_NAMES) == set()
    assert {"review_status", "publication_status"} <= properties

    # docs.document_extractions.validation_status is a different column of a
    # different table and is not part of the reporting pair, so the extraction
    # schemas keep the pack's name for it.
    for name, definition in schema["components"]["schemas"].items():
        if name.startswith("Extraction"):
            continue
        for field in definition.get("properties", {}):
            if field in COLUMN_NAMES:
                raise AssertionError(f"{name} exposes {field}")

    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            if not isinstance(operation, dict):
                continue
            text = str(operation.get("responses", ""))
            for column in COLUMN_NAMES:
                assert column not in text or "Extraction" in text, (path, method, column)
