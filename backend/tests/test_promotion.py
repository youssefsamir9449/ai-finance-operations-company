"""Staging-to-journal promotion (TIS-001 Part 21 F).

The promotion is a controlled action: an approved approval request names the
prepared transaction, every account code comes from the mapping table, and the
result is one balanced journal draft.

The mapping table ships empty because no reference document states a chart of
accounts. These tests supply their own rules through ``mapping_fixture``, which
writes clearly fake account codes straight into the table and removes them
afterwards. Nothing here asserts a real chart of accounts, and no account code
in this file is a real one.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.core.database import apply_scope
from app.modules.finance.models import AccountCodeMapping

DEBIT_CODE = "TEST-FIXTURE-DEBIT"
CREDIT_CODE = "TEST-FIXTURE-CREDIT"


@pytest.fixture()
def mapping_fixture(db):
    """Insert test-only mapping rules and delete them when the test ends."""
    created: list[uuid.UUID] = []

    def add(**fields) -> uuid.UUID:
        apply_scope(db, None, True)
        row = AccountCodeMapping(created_at=datetime.now(timezone.utc), **fields)
        db.add(row)
        db.commit()
        apply_scope(db, None, True)
        db.expire_all()
        created.append(row.id)
        return row.id

    yield add

    apply_scope(db, None, True)
    for row_id in created:
        row = db.get(AccountCodeMapping, row_id)
        if row is not None:
            db.delete(row)
    db.commit()
    apply_scope(db, None, True)


@pytest.fixture()
def pair(mapping_fixture):
    """A debit and a credit rule for one key."""

    def install(*, client_id=None, currency=None, source_field="transaction_type",
                source_value="bank_fee", debit=DEBIT_CODE, credit=CREDIT_CODE):
        mapping_fixture(
            client_id=client_id, currency=currency, source_field=source_field,
            source_value=source_value, side="debit", account_code=debit,
        )
        mapping_fixture(
            client_id=client_id, currency=currency, source_field=source_field,
            source_value=source_value, side="credit", account_code=credit,
        )

    return install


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


def _approval(client, headers, approver_headers, draft_id, approve=True) -> str:
    created = client.post(
        "/api/v1/approvals",
        headers=headers,
        json={
            "activity": "Journal posting",
            "approval_type": "founder",
            "requested_action": "journal.promote",
            "target_type": "transaction_staging",
            "target_id": str(draft_id),
        },
    )
    assert created.status_code == 201, created.text
    request_id = created.json()["id"]
    if approve:
        decided = client.post(
            f"/api/v1/approvals/{request_id}/decide",
            headers=approver_headers,
            json={"decision": "approved"},
        )
        assert decided.status_code == 200, decided.text
    return request_id


def _promote(client, headers, draft_id, request_id):
    return client.post(
        f"/api/v1/transaction-drafts/{draft_id}/promote",
        headers=headers,
        json={"approval_request_id": str(request_id)},
    )


def test_the_mapping_table_ships_empty(client, founder_headers):
    listed = client.get("/api/v1/account-code-mappings", headers=founder_headers)
    assert listed.status_code == 200, listed.text
    assert listed.json() == []


def test_promotion_is_refused_when_no_mapping_exists(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    draft = _draft(client, founder_headers, client_id)
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])

    refused = _promote(client, founder_headers, draft["id"], request_id)
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"
    details = refused.json()["error"]["details"]
    assert details["missing_sides"] == {"transaction_type=bank_fee": ["debit", "credit"]}
    assert details["mappings_configured"] == 0

    unchanged = client.get(f"/api/v1/transaction-drafts/{draft['id']}", headers=founder_headers)
    assert unchanged.json()["document_id"] is None
    assert "journal_draft_id" not in unchanged.json() or unchanged.json()["journal_draft_id"] is None


def test_promotion_needs_an_approved_request_for_that_draft(
    client, founder_headers, second_founder_headers, two_clients, pair
):
    client_id = two_clients["a"]
    pair(client_id=client_id)
    draft = _draft(client, founder_headers, client_id)
    other = _draft(client, founder_headers, client_id)

    pending = _approval(client, founder_headers, second_founder_headers, draft["id"], approve=False)
    refused = _promote(client, founder_headers, draft["id"], pending)
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "APPROVAL_REQUIRED"
    assert "pending" in refused.json()["error"]["message"]

    wrong_target = _approval(client, founder_headers, second_founder_headers, other["id"])
    refused = _promote(client, founder_headers, draft["id"], wrong_target)
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"
    assert "does not cover" in refused.json()["error"]["message"]

    missing = _promote(client, founder_headers, draft["id"], uuid.uuid4())
    assert missing.status_code == 404, missing.text

    unknown_draft = _promote(client, founder_headers, uuid.uuid4(), wrong_target)
    assert unknown_draft.status_code == 404, unknown_draft.text


def test_promotion_builds_one_balanced_entry_from_the_mapping(
    client, founder_headers, second_founder_headers, two_clients, pair
):
    client_id = two_clients["a"]
    pair(client_id=client_id, currency="EGP")
    document = client.post(
        f"/api/v1/clients/{client_id}/documents",
        headers=founder_headers,
        json={
            "document_code": f"DOC-{uuid.uuid4().hex[:6]}",
            "document_type": "bank_statement",
            "file_name": "statement.pdf",
            "mime_type": "application/pdf",
            "classification": "financial",
        },
    ).json()
    draft = _draft(client, founder_headers, client_id, document_id=document["id"])
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])

    promoted = _promote(client, founder_headers, draft["id"], request_id)
    assert promoted.status_code == 200, promoted.text
    body = promoted.json()

    assert body["transaction_draft_id"] == draft["id"]
    assert body["journal_reference"] == draft["reference_number"]
    assert body["mapping"]["debit_account_code"] == DEBIT_CODE
    assert body["mapping"]["credit_account_code"] == CREDIT_CODE
    assert body["mapping"]["client_specific"] is True
    assert body["mapping"]["currency_specific"] is True

    lines = body["lines"]
    assert len(lines) == 2
    assert lines[0]["account_code"] == DEBIT_CODE
    assert lines[0]["debit_amount"] == "1250.7500"
    assert lines[0]["credit_amount"] is None
    assert lines[1]["account_code"] == CREDIT_CODE
    assert lines[1]["credit_amount"] == "1250.7500"
    assert lines[1]["debit_amount"] is None
    assert all(line["source_reference"] == document["id"] for line in lines)

    journal = client.get(
        f"/api/v1/journal-drafts/{body['journal_draft_id']}", headers=founder_headers
    )
    assert journal.status_code == 200, journal.text
    assert journal.json()["total_debits"] == journal.json()["total_credits"] == "1250.7500"
    assert journal.json()["journal_status"] == "draft"

    evidence = client.get(
        f"/api/v1/journal-drafts/{body['journal_draft_id']}/evidence", headers=founder_headers
    ).json()
    assert [row["document"]["file_name"] for row in evidence] == ["statement.pdf", "statement.pdf"]


def test_a_second_promotion_of_the_same_draft_is_refused(
    client, founder_headers, second_founder_headers, two_clients, pair
):
    client_id = two_clients["a"]
    pair(client_id=client_id)
    draft = _draft(client, founder_headers, client_id)
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])

    first = _promote(client, founder_headers, draft["id"], request_id)
    assert first.status_code == 200, first.text

    second = _promote(client, founder_headers, draft["id"], request_id)
    assert second.status_code == 409, second.text
    assert second.json()["error"]["code"] == "CONFLICT"
    assert second.json()["error"]["details"]["journal_draft_id"] == first.json()["journal_draft_id"]


def test_promotion_needs_an_amount_and_a_currency(
    client, founder_headers, second_founder_headers, two_clients, pair
):
    client_id = two_clients["a"]
    pair(client_id=client_id)
    bare = _draft(client, founder_headers, client_id, amount=None, currency=None)
    request_id = _approval(client, founder_headers, second_founder_headers, bare["id"])

    refused = _promote(client, founder_headers, bare["id"], request_id)
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"
    assert "positive amount" in refused.json()["error"]["message"]


def test_an_ambiguous_mapping_is_refused_rather_than_guessed(
    client, founder_headers, second_founder_headers, two_clients, pair
):
    client_id = two_clients["a"]
    pair(client_id=client_id, source_field="transaction_type", source_value="bank_fee")
    pair(client_id=client_id, source_field="proposed_account_code", source_value="6100",
         debit="TEST-FIXTURE-OTHER-DEBIT", credit="TEST-FIXTURE-OTHER-CREDIT")
    draft = _draft(client, founder_headers, client_id, proposed_account_code="6100")
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])

    refused = _promote(client, founder_headers, draft["id"], request_id)
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"
    assert "ambiguous" in refused.json()["error"]["message"]


def test_the_client_rule_wins_over_the_rule_for_everyone(
    client, founder_headers, second_founder_headers, two_clients, pair
):
    client_id = two_clients["a"]
    pair(client_id=None, debit="TEST-FIXTURE-GLOBAL-DEBIT", credit="TEST-FIXTURE-GLOBAL-CREDIT")
    pair(client_id=client_id)
    draft = _draft(client, founder_headers, client_id)
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])

    promoted = _promote(client, founder_headers, draft["id"], request_id)
    assert promoted.status_code == 200, promoted.text
    assert promoted.json()["mapping"]["debit_account_code"] == DEBIT_CODE
    assert promoted.json()["mapping"]["client_specific"] is True


def test_another_clients_rule_does_not_apply(
    client, founder_headers, second_founder_headers, two_clients, pair
):
    pair(client_id=two_clients["b"])
    draft = _draft(client, founder_headers, two_clients["a"])
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])

    refused = _promote(client, founder_headers, draft["id"], request_id)
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "RULE_VIOLATION"
    assert "no account-code mapping" in refused.json()["error"]["message"]


def test_a_duplicate_mapping_at_the_same_specificity_is_refused(
    client, founder_headers, two_clients
):
    body = {
        "source_field": "transaction_type",
        "source_value": "bank_fee",
        "side": "debit",
        "account_code": "TEST-FIXTURE-DEBIT",
        "client_id": two_clients["a"],
    }
    first = client.post("/api/v1/account-code-mappings", headers=founder_headers, json=body)
    assert first.status_code == 201, first.text
    try:
        second = client.post("/api/v1/account-code-mappings", headers=founder_headers, json=body)
        assert second.status_code == 409, second.text
        assert second.json()["error"]["code"] == "CONFLICT"
    finally:
        from app.core.database import get_admin_engine, session_factory

        with session_factory(get_admin_engine())() as session:
            apply_scope(session, None, True)
            row = session.execute(
                select(AccountCodeMapping).where(AccountCodeMapping.id == uuid.UUID(first.json()["id"]))
            ).scalar_one()
            session.delete(row)
            session.commit()


def test_a_mapping_must_be_keyed_on_a_known_field(client, founder_headers):
    refused = client.post(
        "/api/v1/account-code-mappings",
        headers=founder_headers,
        json={
            "source_field": "description",
            "source_value": "Bank charges",
            "side": "debit",
            "account_code": "TEST-FIXTURE-DEBIT",
        },
    )
    assert refused.status_code == 422, refused.text
    assert refused.json()["error"]["code"] == "VALIDATION_FAILED"
    assert set(refused.json()["error"]["details"]["allowed"]) == {
        "proposed_account_code",
        "transaction_type",
    }


def test_a_portal_user_cannot_promote_or_write_mappings(
    client, founder_headers, second_founder_headers, client_user, two_clients, pair
):
    client_id = two_clients["a"]
    pair(client_id=client_id)
    draft = _draft(client, founder_headers, client_id)
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])

    refused = _promote(client, client_user["headers"], draft["id"], request_id)
    assert refused.status_code == 403, refused.text

    mapping_write = client.post(
        "/api/v1/account-code-mappings",
        headers=client_user["headers"],
        json={
            "source_field": "transaction_type",
            "source_value": "bank_fee",
            "side": "debit",
            "account_code": "TEST-FIXTURE-DEBIT",
        },
    )
    assert mapping_write.status_code == 403, mapping_write.text
