"""The approved mapping key, its resolution order, and the chart it validates against.

Founder decision 2026-12-09, migration 0031. What these tests hold the system to:
the key is the five columns and nothing else, a currency-specific rule beats the
general one, a rule answers nothing before it is approved, approval refuses
without the accounts in that client's chart, two general rules cannot both exist,
and a rule cannot name another client's legal entity.
"""
from __future__ import annotations

import uuid

import pytest


def _entity(client, headers, client_id, name="Mapping Entity") -> str:
    created = client.post(
        f"/api/v1/clients/{client_id}/entities",
        headers=headers,
        json={
            "legal_name": f"{name} {uuid.uuid4().hex[:6]}",
            "country_code": "EG",
            "functional_currency": "EGP",
        },
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def _account(client, headers, client_id, code, entity_id=None):
    return client.post(
        "/api/v1/client-accounts",
        headers=headers,
        json={
            "client_id": client_id,
            "entity_id": entity_id,
            "account_code": code,
            "account_name": f"Account {code}",
        },
    )


def _rule(client, headers, client_id, entity_id, **overrides):
    payload = {
        "client_id": client_id,
        "entity_id": entity_id,
        "transaction_type": "bank_fee",
        "proposed_account_code": "6100",
        "debit_account_code": "6100",
        "credit_account_code": "1010",
    }
    payload.update(overrides)
    return client.post("/api/v1/account-code-mappings", headers=headers, json=payload)


def _approve(client, headers, rule_id):
    return client.post(f"/api/v1/account-code-mappings/{rule_id}/approve", headers=headers)


def _draft(client, headers, client_id, entity_id=None, **overrides) -> dict:
    payload = {
        "entity_id": entity_id,
        "proposed_account_code": "6100",
        "transaction_type": "bank_fee",
        "transaction_date": "2026-11-30",
        "reference_number": f"TX-{uuid.uuid4().hex[:6]}",
        "description": "Bank charges",
        "amount": "1250.7500",
        "currency": "EGP",
    }
    payload.update(overrides)
    created = client.post(
        f"/api/v1/clients/{client_id}/transaction-drafts", headers=headers, json=payload
    )
    assert created.status_code == 201, created.text
    return created.json()


def _approval(client, headers, approver_headers, draft_id) -> str:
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


@pytest.fixture()
def charted(client, founder_headers, two_clients):
    """Client A with an entity and the four accounts its rules will name."""
    client_id = two_clients["a"]
    entity_id = _entity(client, founder_headers, client_id)
    for code in ("6100", "1010", "6200", "1020"):
        created = _account(client, founder_headers, client_id, code)
        assert created.status_code == 201, created.text
    return {"client_id": client_id, "entity_id": entity_id}


def test_a_rule_is_recorded_as_a_draft_with_the_approved_key(charted, client, founder_headers):
    created = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    assert created.status_code == 201, created.text
    rule = created.json()
    assert rule["status"] == "draft"
    assert rule["currency_code"] is None
    assert rule["approved_at"] is None
    assert rule["debit_account_code"] == "6100"
    assert rule["credit_account_code"] == "1010"


def test_a_draft_rule_answers_nothing_and_the_transaction_is_queued(
    charted, client, founder_headers, second_founder_headers
):
    created = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    assert created.status_code == 201, created.text

    draft = _draft(client, founder_headers, charted["client_id"], charted["entity_id"])
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])
    refused = _promote(client, founder_headers, draft["id"], request_id)

    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "MAPPING_REQUIRED"
    assert "exception_id" in refused.json()["error"]["details"]


def test_approval_refuses_until_both_accounts_are_in_the_chart(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    entity_id = _entity(client, founder_headers, client_id)
    created = _rule(client, founder_headers, client_id, entity_id)
    assert created.status_code == 201, created.text

    refused = _approve(client, second_founder_headers, created.json()["id"])
    assert refused.status_code == 422, refused.text
    assert refused.json()["error"]["code"] == "VALIDATION_FAILED"
    assert sorted(refused.json()["error"]["details"]["missing_accounts"]) == ["1010", "6100"]

    # One of the two is not enough.
    assert _account(client, founder_headers, client_id, "6100").status_code == 201
    still_refused = _approve(client, second_founder_headers, created.json()["id"])
    assert still_refused.status_code == 422, still_refused.text
    assert still_refused.json()["error"]["details"]["missing_accounts"] == ["1010"]


def test_an_approved_rule_resolves_and_records_its_approver(
    charted, client, founder_headers, second_founder_headers
):
    created = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    approved = _approve(client, second_founder_headers, created.json()["id"])
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"
    assert approved.json()["approved_at"] is not None

    draft = _draft(client, founder_headers, charted["client_id"], charted["entity_id"])
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])
    promoted = _promote(client, founder_headers, draft["id"], request_id)

    assert promoted.status_code == 200, promoted.text
    body = promoted.json()
    assert body["mapping"]["debit_account_code"] == "6100"
    assert body["mapping"]["credit_account_code"] == "1010"
    assert sorted(line["account_code"] for line in body["lines"]) == ["1010", "6100"]


def test_a_currency_specific_rule_beats_the_general_one(
    charted, client, founder_headers, second_founder_headers
):
    client_id, entity_id = charted["client_id"], charted["entity_id"]
    general = _rule(client, founder_headers, client_id, entity_id)
    specific = _rule(
        client,
        founder_headers,
        client_id,
        entity_id,
        currency_code="EGP",
        debit_account_code="6200",
        credit_account_code="1020",
    )
    for rule in (general, specific):
        assert rule.status_code == 201, rule.text
        assert _approve(client, second_founder_headers, rule.json()["id"]).status_code == 200

    draft = _draft(client, founder_headers, client_id, entity_id, currency="EGP")
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])
    promoted = _promote(client, founder_headers, draft["id"], request_id)

    assert promoted.status_code == 200, promoted.text
    # The EGP rule, not the general one.
    assert promoted.json()["mapping"]["debit_account_code"] == "6200"
    assert promoted.json()["mapping"]["credit_account_code"] == "1020"


def test_the_general_rule_answers_a_currency_that_has_no_specific_rule(
    charted, client, founder_headers, second_founder_headers
):
    client_id, entity_id = charted["client_id"], charted["entity_id"]
    general = _rule(client, founder_headers, client_id, entity_id)
    assert _approve(client, second_founder_headers, general.json()["id"]).status_code == 200
    specific = _rule(client, founder_headers, client_id, entity_id, currency_code="EGP")
    assert _approve(client, second_founder_headers, specific.json()["id"]).status_code == 200

    draft = _draft(client, founder_headers, client_id, entity_id, currency="USD")
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])
    promoted = _promote(client, founder_headers, draft["id"], request_id)

    assert promoted.status_code == 200, promoted.text
    assert promoted.json()["mapping"]["debit_account_code"] == "6100"


def test_two_general_rules_for_the_same_key_cannot_both_exist(
    charted, client, founder_headers
):
    """NULLS NOT DISTINCT is what stops a second currency-agnostic rule."""
    first = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    assert first.status_code == 201, first.text
    second = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    assert second.status_code == 409, second.text
    assert second.json()["error"]["code"] == "CONFLICT"


def test_a_currency_specific_rule_may_sit_beside_the_general_one(
    charted, client, founder_headers
):
    assert _rule(client, founder_headers, charted["client_id"], charted["entity_id"]).status_code == 201
    specific = _rule(
        client, founder_headers, charted["client_id"], charted["entity_id"], currency_code="EGP"
    )
    assert specific.status_code == 201, specific.text


def test_a_rule_cannot_name_another_clients_legal_entity(
    client, founder_headers, two_clients
):
    a, b = two_clients["a"], two_clients["b"]
    other_entity = _entity(client, founder_headers, b, "Other client entity")
    refused = _rule(client, founder_headers, a, other_entity)
    assert refused.status_code == 422, refused.text
    assert "does not belong" in refused.json()["error"]["message"]


def test_a_retired_rule_stops_answering(
    charted, client, founder_headers, second_founder_headers
):
    created = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    rule_id = created.json()["id"]
    assert _approve(client, second_founder_headers, rule_id).status_code == 200

    retired = client.post(f"/api/v1/account-code-mappings/{rule_id}/retire", headers=founder_headers)
    assert retired.status_code == 200, retired.text
    assert retired.json()["status"] == "retired"

    draft = _draft(client, founder_headers, charted["client_id"], charted["entity_id"])
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])
    refused = _promote(client, founder_headers, draft["id"], request_id)
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "MAPPING_REQUIRED"


def test_an_account_for_all_entities_validates_a_rule_for_one_of_them(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    entity_id = _entity(client, founder_headers, client_id)
    for code in ("6100", "1010"):
        assert _account(client, founder_headers, client_id, code).status_code == 201
    created = _rule(client, founder_headers, client_id, entity_id)
    approved = _approve(client, second_founder_headers, created.json()["id"])
    assert approved.status_code == 200, approved.text


def test_an_account_belonging_to_one_entity_does_not_validate_another_entities_rule(
    client, founder_headers, second_founder_headers, two_clients
):
    client_id = two_clients["a"]
    entity_one = _entity(client, founder_headers, client_id, "Entity one")
    entity_two = _entity(client, founder_headers, client_id, "Entity two")
    for code in ("6100", "1010"):
        assert _account(client, founder_headers, client_id, code, entity_one).status_code == 201

    created = _rule(client, founder_headers, client_id, entity_two)
    refused = _approve(client, second_founder_headers, created.json()["id"])
    assert refused.status_code == 422, refused.text
    assert sorted(refused.json()["error"]["details"]["missing_accounts"]) == ["1010", "6100"]


def test_the_chart_of_accounts_is_client_data_and_ships_empty(
    client, founder_headers, two_clients
):
    client_id = two_clients["a"]
    listed = client.get(f"/api/v1/clients/{client_id}/client-accounts", headers=founder_headers)
    assert listed.status_code == 200, listed.text
    assert listed.json() == []

    assert _account(client, founder_headers, client_id, "6100").status_code == 201
    duplicate = _account(client, founder_headers, client_id, "6100")
    assert duplicate.status_code == 422, duplicate.text
    assert "already in this client's chart" in duplicate.json()["error"]["message"]


def test_the_person_who_recorded_a_rule_cannot_approve_it(charted, client, founder_headers):
    created = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    refused = _approve(client, founder_headers, created.json()["id"])
    assert refused.status_code == 422, refused.text
    assert "cannot approve it" in refused.json()["error"]["message"]


def test_retirement_is_recorded_on_the_row_and_the_history_stays(
    charted, client, founder_headers, second_founder_headers
):
    created = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    rule_id = created.json()["id"]
    assert _approve(client, second_founder_headers, rule_id).status_code == 200

    retired = client.post(f"/api/v1/account-code-mappings/{rule_id}/retire", headers=founder_headers)
    assert retired.status_code == 200, retired.text
    body = retired.json()
    assert body["status"] == "retired"
    assert body["retired_at"] is not None
    assert body["retired_by"] is not None
    # The approval record survives retirement untouched.
    assert body["approved_at"] is not None
    assert body["approved_by"] is not None


def test_a_retired_rule_makes_room_for_its_replacement(
    charted, client, founder_headers, second_founder_headers
):
    """The partial unique index covers draft and approved, not history."""
    first = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    assert _approve(client, second_founder_headers, first.json()["id"]).status_code == 200
    assert client.post(
        f"/api/v1/account-code-mappings/{first.json()['id']}/retire", headers=founder_headers
    ).status_code == 200

    replacement = _rule(
        client, founder_headers, charted["client_id"], charted["entity_id"],
        debit_account_code="6200", credit_account_code="1020",
    )
    assert replacement.status_code == 201, replacement.text
    assert _approve(client, second_founder_headers, replacement.json()["id"]).status_code == 200

    listed = client.get("/api/v1/account-code-mappings", headers=founder_headers).json()
    same_key = [
        rule for rule in listed
        if rule["client_id"] == charted["client_id"] and rule["entity_id"] == charted["entity_id"]
    ]
    assert {rule["status"] for rule in same_key} == {"retired", "approved"}


def test_a_retired_rule_cannot_come_back(charted, client, founder_headers, second_founder_headers):
    created = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    rule_id = created.json()["id"]
    assert client.post(f"/api/v1/account-code-mappings/{rule_id}/retire", headers=founder_headers).status_code == 200
    again = _approve(client, second_founder_headers, rule_id)
    assert again.status_code == 409, again.text


def test_approval_checks_the_proposed_code_as_well(charted, client, founder_headers, second_founder_headers):
    """FO-05 cannot propose a code the chart does not hold."""
    created = _rule(
        client, founder_headers, charted["client_id"], charted["entity_id"],
        proposed_account_code="6999",
    )
    assert created.status_code == 201, created.text
    refused = _approve(client, second_founder_headers, created.json()["id"])
    assert refused.status_code == 422, refused.text
    assert refused.json()["error"]["details"]["missing_accounts"] == ["6999"]


def test_a_transaction_that_needs_a_distribution_goes_to_the_queue(
    charted, client, founder_headers, second_founder_headers
):
    created = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    assert _approve(client, second_founder_headers, created.json()["id"]).status_code == 200

    draft = _draft(client, founder_headers, charted["client_id"], charted["entity_id"],
                   requires_distribution=True)
    request_id = _approval(client, founder_headers, second_founder_headers, draft["id"])
    refused = _promote(client, founder_headers, draft["id"], request_id)
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "MAPPING_REQUIRED"
    assert "distribution" in refused.json()["error"]["message"]


def test_the_proposal_keeps_its_source_confidence_and_evidence(
    charted, client, founder_headers
):
    draft = _draft(
        client, founder_headers, charted["client_id"], charted["entity_id"],
        proposed_account_source="FO-05",
        proposed_account_confidence=0.87,
        proposed_account_evidence={"rule": "vendor history", "sample": 12},
        external_account_code="6100-EXT",
        external_account_code_source="odoo:account.account",
    )
    assert draft["proposed_account_source"] == "FO-05"
    assert float(draft["proposed_account_confidence"]) == 0.87
    assert draft["proposed_account_evidence"] == {"rule": "vendor history", "sample": 12}
    assert draft["external_account_code"] == "6100-EXT"


def test_the_downgrade_refuses_once_a_rule_exists(charted, client, founder_headers, admin_session):
    """A downgrade is a schema reversal for an empty database, not a rollback.

    Founder decision 2026-12-09: with mapping or chart data present, the way back
    is a restore or a corrective migration, never a drop.
    """
    import importlib

    from sqlalchemy import text
    from sqlalchemy.exc import InternalError

    guard = importlib.import_module("migrations.versions.0031_mapping_rules_v2")

    # A rule exists (the charted fixture recorded accounts; this test records one).
    created = _rule(client, founder_headers, charted["client_id"], charted["entity_id"])
    assert created.status_code == 201, created.text

    with pytest.raises(InternalError):
        admin_session.execute(text(guard.REFUSE_DOWNGRADE_WITH_DATA))
    # The statement aborted the transaction; clear it so the shared session stays
    # usable for the rest of the suite.
    admin_session.rollback()
