"""FO-05 Transaction Classification: a proposal, its provenance, and its refusals.

Founder decision 2026-12-09. What these tests prove is the wiring around the
model: the classifier sits behind a provider, a proposal is validated against the
client's chart before it is recorded, a code outside that chart is a refusal
rather than a fallback, a split goes to the human exception queue with no
account, and a stub is recorded as a stub so nothing here can be read later as
the output of a model that never ran.

What they do not prove: the live model call. No OpenAI key exists, so the only
provider these tests use is the stub.
"""
from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from app.modules.finance import classification
from app.modules.finance.classification import StubClassificationProvider


def _new_client(client, headers) -> str:
    suffix = uuid.uuid4().hex[:6]
    created = client.post(
        "/api/v1/clients",
        headers=headers,
        json={
            "client_code": f"FO05-{suffix}",
            "legal_name": f"Classification Client {suffix}",
            "data_classification": "synthetic",
        },
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def _account(client, headers, client_id, code):
    return client.post(
        "/api/v1/client-accounts",
        headers=headers,
        json={
            "client_id": client_id,
            "account_code": code,
            "account_name": f"Account {code}",
        },
    )


def _draft(client, headers, client_id):
    created = client.post(
        f"/api/v1/clients/{client_id}/transaction-drafts",
        headers=headers,
        json={
            "transaction_type": "bank_fee",
            "description": "monthly account maintenance fee",
            "amount": "1250.7500",
            "currency": "EGP",
        },
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


@pytest.fixture()
def provider(monkeypatch):
    """Install a stub provider, and hand the test a way to shape its answer."""

    def install(**answer):
        stub = StubClassificationProvider(**answer)
        monkeypatch.setattr(classification, "build_provider", lambda settings=None: stub)
        return stub

    return install


def test_a_proposal_in_the_chart_is_recorded_with_its_provenance(
    client, founder_headers, provider
):
    client_id = _new_client(client, founder_headers)
    assert _account(client, founder_headers, client_id, "6100").status_code == 201
    draft_id = _draft(client, founder_headers, client_id)
    provider(account_code="6100", confidence=Decimal("0.4200"))

    ran = client.post(f"/api/v1/transaction-drafts/{draft_id}/classify", headers=founder_headers)
    assert ran.status_code == 200, ran.text
    body = ran.json()
    assert body["proposed_account_code"] == "6100"
    assert body["proposed_account_source"] == "stub:v0"
    assert Decimal(str(body["proposed_account_confidence"])) == Decimal("0.4200")
    assert body["proposed_account_evidence"]["stub"] is True


def test_a_stubbed_proposal_is_recorded_as_a_stub_and_never_as_a_classification(
    client, founder_headers, provider, admin_session
):
    from sqlalchemy import text

    from app.core.database import apply_scope

    client_id = _new_client(client, founder_headers)
    assert _account(client, founder_headers, client_id, "6100").status_code == 201
    draft_id = _draft(client, founder_headers, client_id)
    provider(account_code="6100")
    client.post(f"/api/v1/transaction-drafts/{draft_id}/classify", headers=founder_headers)

    apply_scope(admin_session, None, True)
    payload = admin_session.execute(
        text(
            "SELECT event_payload FROM audit.audit_events WHERE entity_id = :id "
            "AND event_type = 'transaction_draft.account_proposed'"
        ),
        {"id": str(draft_id)},
    ).scalar_one()
    assert payload["stub"] is True
    assert payload["source"] == "stub:v0"

    # And the draft is still a draft: a proposal never moves it towards promotion.
    detail = client.get(f"/api/v1/transaction-drafts/{draft_id}", headers=founder_headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["transaction_status"] in (None, "staged", "mapping_required")


def test_a_code_outside_the_chart_is_refused_and_nothing_is_written(
    client, founder_headers, provider
):
    client_id = _new_client(client, founder_headers)
    assert _account(client, founder_headers, client_id, "6100").status_code == 201
    draft_id = _draft(client, founder_headers, client_id)
    provider(account_code="9999")

    refused = client.post(
        f"/api/v1/transaction-drafts/{draft_id}/classify", headers=founder_headers
    )
    assert refused.status_code == 422, refused.text
    assert "not in this client's chart" in refused.json()["error"]["message"]

    detail = client.get(f"/api/v1/transaction-drafts/{draft_id}", headers=founder_headers)
    assert detail.json()["proposed_account_code"] is None
    assert detail.json()["proposed_account_source"] is None


def test_no_provider_configured_is_a_refusal_and_not_a_fallback(
    client, founder_headers, monkeypatch
):
    monkeypatch.setattr(classification, "build_provider", lambda settings=None: None)
    client_id = _new_client(client, founder_headers)
    assert _account(client, founder_headers, client_id, "6100").status_code == 201
    draft_id = _draft(client, founder_headers, client_id)

    refused = client.post(
        f"/api/v1/transaction-drafts/{draft_id}/classify", headers=founder_headers
    )
    assert refused.status_code == 422, refused.text
    assert "no classification provider" in refused.json()["error"]["message"]

    detail = client.get(f"/api/v1/transaction-drafts/{draft_id}", headers=founder_headers)
    assert detail.json()["proposed_account_code"] is None


def test_a_split_goes_to_the_exception_queue_and_gets_no_account(
    client, founder_headers, provider
):
    client_id = _new_client(client, founder_headers)
    assert _account(client, founder_headers, client_id, "6100").status_code == 201
    draft_id = _draft(client, founder_headers, client_id)
    provider(account_code="6100", requires_distribution=True)

    routed = client.post(
        f"/api/v1/transaction-drafts/{draft_id}/classify", headers=founder_headers
    )
    assert routed.status_code == 409, routed.text
    exception_id = routed.json()["error"]["details"]["exception_id"]
    assert exception_id

    detail = client.get(f"/api/v1/transaction-drafts/{draft_id}", headers=founder_headers)
    assert detail.json()["requires_distribution"] is True
    assert detail.json()["proposed_account_code"] is None

    queued = client.get(f"/api/v1/exceptions/{exception_id}", headers=founder_headers)
    assert queued.status_code == 200, queued.text
    assert queued.json()["category"] == "split_required"


def test_a_confidence_outside_zero_to_one_is_refused(client, founder_headers, provider):
    client_id = _new_client(client, founder_headers)
    assert _account(client, founder_headers, client_id, "6100").status_code == 201
    draft_id = _draft(client, founder_headers, client_id)
    provider(account_code="6100", confidence=Decimal("1.5000"))

    refused = client.post(
        f"/api/v1/transaction-drafts/{draft_id}/classify", headers=founder_headers
    )
    assert refused.status_code == 422, refused.text
    assert "confidence" in refused.json()["error"]["message"]

    detail = client.get(f"/api/v1/transaction-drafts/{draft_id}", headers=founder_headers)
    assert detail.json()["proposed_account_code"] is None


def test_the_provider_seam_takes_a_real_model_without_touching_this_module():
    """The swap a live model needs: one class with one method."""

    class ModelProvider(classification.ClassificationProvider):
        name = "openai:test"

        def propose(self, request):
            return classification.Proposal(
                account_code="6100",
                confidence=Decimal("0.9000"),
                evidence={"model": "test", "prompt_version": "v1"},
            )

    seen = {}

    class Capture(classification.ClassificationProvider):
        name = "capture"

        def propose(self, request):
            seen["request"] = request
            return ModelProvider().propose(request)

    request = classification.ClassificationRequest(
        client_id=uuid.uuid4(),
        entity_id=None,
        transaction_type="bank_fee",
        description="fee",
        amount=Decimal("10"),
        currency="EGP",
    )
    proposal = Capture().propose(request)
    assert proposal.account_code == "6100"
    assert proposal.evidence.get("stub") is not True
    assert seen["request"].transaction_type == "bank_fee"
