"""Staging-to-journal promotion (TIS-001 Part 21 F).

The promotion is a controlled action: an approved approval request names the
prepared transaction, every account code comes from the mapping table, and the
result is one balanced journal draft.

The mapping table ships empty because no reference document states a chart of
accounts, and it cannot even carry a rule until the founder approves the
migration that gives it the composite key. The one success-path test stands a
fixture rule in front of the resolver; its account codes are obviously fake and
belong to no real chart of accounts.
"""
from __future__ import annotations

import uuid

from app.modules.finance import promotion

DEBIT_CODE = "TEST-FIXTURE-DEBIT"
CREDIT_CODE = "TEST-FIXTURE-CREDIT"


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


def test_the_mapping_table_holds_no_seeded_rule(client, founder_headers, two_clients):
    """The seed states no mapping rule, so a client with none recorded lists none.

    The suite shares one database, so this asks about a client this test created
    rather than about the whole table.
    """
    client_id = two_clients["a"]
    listed = client.get("/api/v1/account-code-mappings", headers=founder_headers)
    assert listed.status_code == 200, listed.text
    assert [rule for rule in listed.json() if rule["client_id"] == client_id] == []


def test_promotion_needs_an_approved_request_for_that_draft(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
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


def test_promotion_without_an_approved_rule_queues_the_transaction_for_a_human(
    client, founder_headers, second_founder_headers, two_clients
):
    """No rule means a human decides. Never a suspense account, never a drop."""
    client_id = two_clients["a"]
    draft = _draft(client, founder_headers, client_id)
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])

    refused = _promote(client, founder_headers, draft["id"], request_id)
    assert refused.status_code == 409, refused.text
    error = refused.json()["error"]
    assert error["code"] == "MAPPING_REQUIRED"
    assert error["details"]["key"] == {
        "client_id": client_id,
        "legal_entity_id": None,
        "transaction_type": "bank_fee",
        "proposed_account_code": None,
    }
    exception_id = error["details"]["exception_id"]
    assert error["details"]["transaction_status"] == "mapping_required"

    queued = client.get(f"/api/v1/exceptions/{exception_id}", headers=founder_headers)
    assert queued.status_code == 200, queued.text
    assert queued.json()["category"] == "mapping_required"

    after = client.get(f"/api/v1/transaction-drafts/{draft['id']}", headers=founder_headers)
    assert after.json()["transaction_status"] == "mapping_required"
    assert after.json()["journal_draft_id"] is None
    drafts = client.get(
        f"/api/v1/clients/{client_id}/journal-drafts", headers=founder_headers
    )
    assert drafts.status_code in (200, 404), drafts.text
    if drafts.status_code == 200:
        assert drafts.json() == []


def _fixture_rule(client_id: str) -> promotion.ResolvedMapping:
    return promotion.ResolvedMapping(
        client_id=client_id,
        legal_entity_id=None,
        transaction_type="bank_fee",
        proposed_account_code="6100",
        debit_account_code="TEST-FIXTURE-DEBIT",
        credit_account_code="TEST-FIXTURE-CREDIT",
        rule_id=None,
    )


def test_promotion_builds_one_balanced_draft_and_never_posts(
    client, founder_headers, second_founder_headers, two_clients, monkeypatch
):
    """The success path, with a test-only rule: nothing here is a real account."""
    client_id = two_clients["a"]
    monkeypatch.setattr(promotion, "resolve", lambda db, staging: _fixture_rule(client_id))
    draft = _draft(client, founder_headers, client_id)
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])

    promoted = _promote(client, founder_headers, draft["id"], request_id)
    assert promoted.status_code == 200, promoted.text
    body = promoted.json()
    assert body["mapping"]["debit_account_code"] == "TEST-FIXTURE-DEBIT"
    assert body["mapping"]["credit_account_code"] == "TEST-FIXTURE-CREDIT"
    assert body["mapping"]["transaction_type"] == "bank_fee"
    assert [line["account_code"] for line in body["lines"]] == [
        "TEST-FIXTURE-DEBIT",
        "TEST-FIXTURE-CREDIT",
    ]

    entry = client.get(f"/api/v1/journal-drafts/{body['journal_draft_id']}", headers=founder_headers)
    assert entry.status_code == 200, entry.text
    assert entry.json()["journal_status"] == "draft"
    assert entry.json()["total_debits"] == entry.json()["total_credits"]

    staged = client.get(f"/api/v1/transaction-drafts/{draft['id']}", headers=founder_headers)
    assert staged.json()["transaction_status"] == "promoted"

    confirmation = client.get(
        f"/api/v1/journal-drafts/{body['journal_draft_id']}/posting-confirmation",
        headers=founder_headers,
    )
    assert confirmation.status_code == 200, confirmation.text
    assert confirmation.json()["posted"] is False

    again = _promote(client, founder_headers, draft["id"], request_id)
    assert again.status_code == 409, again.text


def test_a_conflicting_classification_is_refused_rather_than_guessed(
    client, founder_headers, second_founder_headers, two_clients, monkeypatch
):
    client_id = two_clients["a"]

    def conflict(db, staging):
        raise promotion.MappingConflict("two approved rules answer this key with different accounts")

    monkeypatch.setattr(promotion, "resolve", conflict)
    draft = _draft(client, founder_headers, client_id)
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])

    refused = _promote(client, founder_headers, draft["id"], request_id)
    assert refused.status_code == 422, refused.text
    assert refused.json()["error"]["code"] == "VALIDATION_FAILED"
    assert "conflicts" in refused.json()["error"]["message"]
    after = client.get(f"/api/v1/transaction-drafts/{draft['id']}", headers=founder_headers)
    assert after.json()["transaction_status"] == "staged"
    assert after.json()["journal_draft_id"] is None


def test_a_rule_is_recorded_as_a_draft_and_cannot_be_approved_without_a_chart(
    client, founder_headers, second_founder_headers, two_clients
):
    """The approved key is recorded, and it answers nothing until it is approved."""
    client_id = two_clients["a"]
    created_entity = client.post(
        f"/api/v1/clients/{client_id}/entities",
        headers=founder_headers,
        json={"legal_name": "Promotion Entity", "country_code": "EG", "functional_currency": "EGP"},
    )
    assert created_entity.status_code == 201, created_entity.text
    entity_id = created_entity.json()["id"]

    created = client.post(
        "/api/v1/account-code-mappings",
        headers=founder_headers,
        json={
            "client_id": client_id,
            "entity_id": entity_id,
            "transaction_type": "bank_fee",
            "proposed_account_code": "6100",
            "debit_account_code": "6100",
            "credit_account_code": "1010",
        },
    )
    assert created.status_code == 201, created.text
    rule = created.json()
    assert rule["status"] == "draft"
    assert rule["currency_code"] is None

    refused = client.post(
        f"/api/v1/account-code-mappings/{rule['id']}/approve", headers=second_founder_headers
    )
    assert refused.status_code == 422, refused.text
    assert refused.json()["error"]["code"] == "VALIDATION_FAILED"
    assert "chart of accounts" in refused.json()["error"]["message"]
