"""Client support tickets and the accounting adapter seam (TIS-001 Milestone 9).

The support side is real and runs against the database. The adapter side proves
the interface and the refusal: no provider is configured, so the only truthful
answer is 503, and a provider that cannot do an operation is refused by name.
"""
from __future__ import annotations

import uuid

import pytest

from app.integrations.accounting import registry
from app.integrations.accounting.base import AdapterResult, call


def _open(client, headers, client_id, subject="Missing November statement"):
    response = client.post(
        f"/api/v1/clients/{client_id}/support-requests",
        headers=headers,
        json={"subject": subject, "body": "We cannot find the November bank statement."},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_a_client_opens_a_ticket_and_corporate_sees_it(
    client, founder_headers, client_user, two_clients
):
    client_id = two_clients["a"]
    ticket = _open(client, client_user["headers"], client_id)
    assert ticket["status"] == "open"
    assert ticket["opened_by_client_user"] is True

    listed = client.get(
        f"/api/v1/clients/{client_id}/support-requests", headers=founder_headers
    )
    assert listed.status_code == 200, listed.text
    assert [row["id"] for row in listed.json()] == [ticket["id"]]


def test_another_clients_ticket_is_invisible(client, founder_headers, client_user, two_clients):
    other = _open(client, founder_headers, two_clients["b"])
    refused = client.get(
        f"/api/v1/support-requests/{other['id']}", headers=client_user["headers"]
    )
    assert refused.status_code == 404, refused.text
    hidden = client.get(
        f"/api/v1/clients/{two_clients['b']}/support-requests",
        headers=client_user["headers"],
    )
    assert hidden.status_code == 404, hidden.text


def test_the_internal_note_is_corporate_only(
    client, founder_headers, client_user, two_clients
):
    """TIS-001 Part 8.4: a client never sees internal discussion."""
    client_id = two_clients["a"]
    ticket = _open(client, client_user["headers"], client_id)
    noted = client.post(
        f"/api/v1/support-requests/{ticket['id']}/update",
        headers=founder_headers,
        json={"internal_note": "internal: waiting on the bank feed", "status": "in_progress"},
    )
    assert noted.status_code == 200, noted.text
    assert noted.json()["internal_note"].startswith("internal:")

    seen_by_client = client.get(
        f"/api/v1/support-requests/{ticket['id']}", headers=client_user["headers"]
    )
    assert seen_by_client.status_code == 200, seen_by_client.text
    assert seen_by_client.json()["internal_note"] is None
    assert seen_by_client.json()["status"] == "in_progress"

    refused = client.post(
        f"/api/v1/support-requests/{ticket['id']}/update",
        headers=client_user["headers"],
        json={"internal_note": "let me write an internal note"},
    )
    assert refused.status_code == 422, refused.text
    assert "corporate-only" in refused.json()["error"]["message"]


def test_the_status_moves_forward_and_a_closed_ticket_stays_closed(
    client, founder_headers, client_user, two_clients
):
    client_id = two_clients["a"]
    ticket = _open(client, client_user["headers"], client_id)
    for status in ("in_progress", "resolved", "closed"):
        moved = client.post(
            f"/api/v1/support-requests/{ticket['id']}/update",
            headers=founder_headers,
            json={"status": status},
        )
        assert moved.status_code == 200, moved.text
        assert moved.json()["status"] == status

    reopened = client.post(
        f"/api/v1/support-requests/{ticket['id']}/update",
        headers=founder_headers,
        json={"status": "open"},
    )
    assert reopened.status_code == 422, reopened.text
    assert "cannot move" in reopened.json()["error"]["message"]


def test_a_resolved_ticket_can_be_reopened_by_the_client(
    client, founder_headers, client_user, two_clients
):
    client_id = two_clients["a"]
    ticket = _open(client, client_user["headers"], client_id)
    for status in ("resolved",):
        client.post(
            f"/api/v1/support-requests/{ticket['id']}/update",
            headers=founder_headers,
            json={"status": status},
        )
    reopened = client.post(
        f"/api/v1/support-requests/{ticket['id']}/update",
        headers=client_user["headers"],
        json={"status": "open"},
    )
    assert reopened.status_code == 200, reopened.text
    assert reopened.json()["status"] == "open"


# --- the accounting adapter seam -----------------------------------------
def test_no_accounting_adapter_is_configured(client, founder_headers):
    listed = client.get("/api/v1/integrations/accounting/adapters", headers=founder_headers)
    assert listed.status_code == 200, listed.text
    assert listed.json()["configured"] == []
    assert "create_draft_journal" in listed.json()["operations"]

    refused = client.post(
        "/api/v1/integrations/accounting/quickbooks/verify", headers=founder_headers
    )
    assert refused.status_code == 503, refused.text
    assert refused.json()["error"]["code"] == "ADAPTER_UNAVAILABLE"
    assert refused.json()["error"]["details"]["configured"] == []


def test_a_provider_that_cannot_do_an_operation_is_refused_by_name():
    class PartialAdapter:
        external_system = "fixture-provider"
        capabilities = frozenset({"verify_connection"})

        def verify_connection(self) -> AdapterResult:
            return AdapterResult(external_system=self.external_system, execution_status="succeeded")

        def create_draft_journal(self, **kwargs) -> AdapterResult:  # pragma: no cover
            raise AssertionError("an unsupported operation must never be reached")

    adapter = PartialAdapter()
    ok = call(adapter, "verify_connection")
    assert ok.execution_status == "succeeded"

    refused = call(adapter, "create_draft_journal")
    assert refused.execution_status == "not_supported"
    assert "does not support" in (refused.error or "")


def test_a_registered_adapter_is_used_and_then_forgotten(client, founder_headers):
    class Adapter:
        external_system = "fixture-provider"
        capabilities = frozenset({"verify_connection"})

        def verify_connection(self) -> AdapterResult:
            return AdapterResult(external_system=self.external_system, execution_status="succeeded")

    registry.register("fixture-provider", Adapter)
    try:
        listed = client.get("/api/v1/integrations/accounting/adapters", headers=founder_headers)
        assert listed.json()["configured"] == ["fixture-provider"]
        verified = client.post(
            "/api/v1/integrations/accounting/fixture-provider/verify", headers=founder_headers
        )
        assert verified.status_code == 200, verified.text
        assert verified.json()["execution_status"] == "succeeded"
    finally:
        registry.unregister("fixture-provider")
    after = client.get("/api/v1/integrations/accounting/adapters", headers=founder_headers)
    assert after.json()["configured"] == []
