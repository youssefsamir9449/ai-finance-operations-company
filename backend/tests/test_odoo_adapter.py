"""The Odoo adapter, against a stub transport (TIS-001 Part 13.2).

Nothing here contacts an Odoo instance: every call goes through a recording stub,
which is also how the request shape is asserted. What these tests pin down is the
part that would otherwise be discovered against a client's live database: where
the ids go, that an error is never reported as an empty success, that a truncated
read is refused instead of trusted, and that a draft stays a draft.
"""
from __future__ import annotations

import pathlib

import pytest

from app.integrations import Response, TransportError, call
from app.integrations.accounting import registry
from app.integrations.accounting.odoo import CAPABILITIES, OdooAdapter


class RecordingTransport:
    """Answers from a handler and keeps every request it was asked to make."""

    def __init__(self, handler) -> None:
        self._handler = handler
        self.requests: list[dict] = []

    def request(self, method, url, *, headers=None, json=None):
        self.requests.append(
            {"method": method, "url": url, "headers": dict(headers or {}), "json": json}
        )
        return self._handler(method, url, headers or {}, json)

    # convenience for assertions
    @property
    def urls(self) -> list[str]:
        return [r["url"] for r in self.requests]


def json2(handler):
    """A transport for the JSON-2 style, answering by URL suffix."""
    return RecordingTransport(handler)


def adapter(transport, **overrides) -> OdooAdapter:
    kwargs = dict(
        base_url="https://acme.odoo.example",
        database="acme",
        api_key="key-123",
        api_style="json2",
        company_id=1,
        page_size=3,
        max_pages=3,
    )
    kwargs.update(overrides)
    return OdooAdapter(transport, **kwargs)


def test_the_json2_call_carries_the_bearer_key_and_the_database():
    transport = json2(lambda m, u, h, b: Response(200, [{"id": 1, "name": "Acme"}]))
    result = adapter(transport).verify_connection()

    assert result.execution_status == "succeeded"
    request = transport.requests[0]
    assert request["url"] == "https://acme.odoo.example/json/2/res.company/search_read"
    assert request["headers"]["Authorization"] == "bearer key-123"
    assert request["headers"]["X-Odoo-Database"] == "acme"
    assert request["json"]["fields"] == ["id", "name", "currency_id"]


def test_the_jsonrpc_style_logs_in_first_and_then_calls_execute_kw():
    def handler(method, url, headers, body):
        params = body["params"]
        if params["service"] == "common":
            return Response(200, {"jsonrpc": "2.0", "result": 7})
        return Response(200, {"jsonrpc": "2.0", "result": [{"id": 1, "name": "Acme"}]})

    transport = RecordingTransport(handler)
    result = adapter(transport, api_style="jsonrpc", login="ops@acme.example").verify_connection()

    assert result.execution_status == "succeeded"
    login_body, call_body = transport.requests[0]["json"], transport.requests[1]["json"]
    assert login_body["params"]["args"] == ["acme", "ops@acme.example", "key-123"]
    args = call_body["params"]["args"]
    assert args[:5] == ["acme", 7, "key-123", "res.company", "search_read"]
    assert "Authorization" not in transport.requests[1]["headers"]


def test_an_http_error_becomes_a_failed_result_with_the_reason():
    transport = json2(lambda m, u, h, b: Response(401, {"message": "Invalid apikey"}))
    result = adapter(transport).verify_connection()

    assert result.execution_status == "failed"
    assert "401" in result.error and "Invalid apikey" in result.error
    assert result.payload is None


def test_a_jsonrpc_error_envelope_with_http_200_is_a_failure_not_a_success():
    def handler(method, url, headers, body):
        if body["params"]["service"] == "common":
            return Response(200, {"jsonrpc": "2.0", "result": 7})
        return Response(
            200,
            {"jsonrpc": "2.0", "error": {"code": 200, "message": "Access Denied"}},
        )

    result = adapter(
        RecordingTransport(handler), api_style="jsonrpc", login="ops@acme.example"
    ).get_chart_of_accounts()
    assert result.execution_status == "failed"
    assert "Access Denied" in result.error


def test_a_transport_that_never_answers_is_a_failure_not_an_empty_result():
    def handler(method, url, headers, body):
        raise TransportError("connection reset")

    result = adapter(json2(handler)).get_suppliers()
    assert result.execution_status == "failed"
    assert "did not answer" in result.error


def test_a_database_with_no_company_is_a_failure():
    result = adapter(json2(lambda m, u, h, b: Response(200, []))).verify_connection()
    assert result.execution_status == "failed"
    assert "no company" in result.error


def test_the_chart_of_accounts_reads_the_account_model():
    rows = [{"id": 11, "code": "1000", "name": "Cash", "account_type": "asset_cash"}]
    transport = json2(lambda m, u, h, b: Response(200, rows))
    result = adapter(transport).get_chart_of_accounts()

    assert result.execution_status == "succeeded"
    assert result.payload == rows
    assert transport.urls[0].endswith("/json/2/account.account/search_read")
    assert transport.requests[0]["json"]["domain"] == [
        ["company_ids", "in", [1]],
        ["deprecated", "=", False],
    ]


def test_a_read_that_runs_past_the_page_cap_is_refused_rather_than_truncated():
    def handler(method, url, headers, body):
        return Response(200, [{"id": body["offset"] + i} for i in range(3)])

    result = adapter(json2(handler)).get_transactions()
    assert result.execution_status == "failed"
    assert "narrow the window" in result.error


def test_pagination_walks_pages_until_a_short_one_and_returns_every_record():
    pages = {0: [{"id": 1}, {"id": 2}, {"id": 3}], 3: [{"id": 4}, {"id": 5}]}

    def handler(method, url, headers, body):
        return Response(200, pages[body["offset"]])

    result = adapter(json2(handler)).get_transactions(date_from="2026-01-01")
    assert result.execution_status == "succeeded"
    assert [row["id"] for row in result.payload] == [1, 2, 3, 4, 5]


def test_bank_statement_lines_are_read_with_their_reconciliation_state():
    transport = json2(lambda m, u, h, b: Response(200, [{"id": 9, "is_reconciled": True}]))
    result = adapter(transport).get_bank_transactions()

    assert result.execution_status == "succeeded"
    assert transport.urls[0].endswith("/json/2/account.bank.statement.line/search_read")
    assert "is_reconciled" in transport.requests[0]["json"]["fields"]


def test_a_draft_journal_is_created_and_verified_to_be_a_draft():
    def handler(method, url, headers, body):
        if url.endswith("/account.move/create"):
            return Response(200, [42])
        if url.endswith("/account.move/read"):
            assert body["ids"] == [42]
            return Response(200, [{"id": 42, "name": "JE/2026/0001", "state": "draft"}])
        raise AssertionError(url)

    result = adapter(json2(handler)).create_draft_journal(
        journal={"journal_id": 3, "line_ids": [[0, 0, {"account_id": 1, "debit": 10}]]}
    )
    assert result.execution_status == "succeeded"
    assert result.external_record_id == "42"
    assert result.payload["reused"] is False


def test_a_journal_that_is_not_a_draft_is_reported_as_a_failure():
    def handler(method, url, headers, body):
        if url.endswith("/account.move/create"):
            return Response(200, [42])
        return Response(200, [{"id": 42, "name": "JE/1", "state": "posted"}])

    result = adapter(json2(handler)).create_draft_journal(
        journal={"line_ids": [[0, 0, {"account_id": 1, "debit": 10}]]}
    )
    assert result.execution_status == "failed"
    assert "not draft" in result.error


def test_the_same_idempotency_key_does_not_create_a_second_entry():
    def handler(method, url, headers, body):
        if url.endswith("/account.move/search_read"):
            return Response(200, [{"id": 42, "name": "JE/1", "state": "draft", "ref": "inv-7"}])
        raise AssertionError("create must not be reached when the reference already exists")

    transport = json2(handler)
    result = adapter(transport).create_draft_journal(
        journal={"line_ids": [[0, 0, {"account_id": 1, "debit": 10}]]}, idempotency_key="inv-7"
    )
    assert result.execution_status == "succeeded"
    assert result.payload["reused"] is True
    assert result.external_record_id == "42"


def test_a_journal_without_lines_is_refused_before_any_call_is_made():
    transport = json2(lambda m, u, h, b: pytest.fail("no call expected"))
    result = adapter(transport).create_draft_journal(journal={"journal_id": 3})
    assert result.execution_status == "failed"
    assert transport.requests == []


def test_transaction_status_reads_one_move_and_refuses_a_non_numeric_id():
    def handler(method, url, headers, body):
        return Response(200, [{"id": 42, "name": "JE/1", "state": "posted", "amount_total": 10}])

    good = adapter(json2(handler)).get_transaction_status("42")
    assert good.execution_status == "succeeded"
    assert good.payload["state"] == "posted"

    bad = adapter(json2(handler)).get_transaction_status("JE/1")
    assert bad.execution_status == "failed"
    assert "not an Odoo record id" in bad.error


def test_refreshing_credentials_is_unsupported_and_says_why():
    transport = json2(lambda m, u, h, b: pytest.fail("no call expected"))
    result = adapter(transport).refresh_credentials()
    assert result.execution_status == "not_supported"
    assert "three months" in result.error
    assert transport.requests == []


def test_the_interface_refuses_refresh_before_the_method_is_reached():
    """Part 13.1: an operation the provider does not offer is refused by name."""
    transport = json2(lambda m, u, h, b: pytest.fail("no call expected"))
    result = call(adapter(transport), "refresh_credentials")
    assert result.execution_status == "not_supported"
    assert "does not support refresh_credentials" in result.error


def test_the_adapter_registers_and_declares_only_specified_capabilities():
    registry.unregister("odoo")
    registry.register("odoo", lambda: adapter(json2(lambda m, u, h, b: Response(200, []))))
    try:
        assert registry.configured() == ["odoo"]
        assert "refresh_credentials" not in CAPABILITIES
    finally:
        registry.unregister("odoo")


def test_the_adapter_opens_no_socket_of_its_own():
    """The module may only reach a provider through the transport."""
    module = pathlib.Path(__file__).resolve().parents[1] / "app/integrations/accounting/odoo.py"
    source = module.read_text()
    for forbidden in ("import requests", "import httpx", "import urllib", "socket."):
        assert forbidden not in source


# --- company scope: one database can hold several companies -----------------
COMPANIES = [
    {"id": 1, "name": "Acme Egypt", "currency_id": [1, "EGP"]},
    {"id": 2, "name": "Acme Gulf", "currency_id": [2, "AED"]},
]


def test_connect_adopts_the_only_company_in_a_single_company_database():
    transport = json2(lambda m, u, h, b: Response(200, COMPANIES[:1]))
    result = adapter(transport, company_id=None).connect()

    assert result.execution_status == "succeeded"
    assert result.payload["company_id"] == 1
    assert result.payload["company_name"] == "Acme Egypt"


def test_connect_refuses_to_guess_between_two_companies():
    transport = json2(lambda m, u, h, b: Response(200, COMPANIES))
    result = adapter(transport, company_id=None).connect()

    assert result.execution_status == "failed"
    assert "2 companies" in result.error
    assert "1: Acme Egypt" in result.error and "2: Acme Gulf" in result.error


def test_connect_refuses_a_company_that_is_not_in_the_database():
    transport = json2(lambda m, u, h, b: Response(200, COMPANIES))
    result = adapter(transport, company_id=9).connect()

    assert result.execution_status == "failed"
    assert "company 9 is not in this database" in result.error


def test_an_unscoped_connection_refuses_to_read_rather_than_reading_everything():
    transport = json2(lambda m, u, h, b: pytest.fail("no read may happen without a scope"))
    unscoped = adapter(transport, company_id=None)

    for operation in (
        "get_chart_of_accounts",
        "get_transactions",
        "get_bank_transactions",
        "get_company_profile",
        "get_customers",
    ):
        result = call(unscoped, operation)
        assert result.execution_status == "failed", operation
        assert "not scoped to a company" in result.error, operation
    assert transport.requests == []


def test_every_read_carries_the_company_scope():
    def handler(method, url, headers, body):
        return Response(200, [{"id": 1}])

    transport = json2(handler)
    scoped = adapter(transport, company_id=2)
    scoped.get_chart_of_accounts()
    scoped.get_transactions()
    scoped.get_bank_transactions()
    scoped.get_company_profile()
    scoped.get_customers()

    chart, moves, lines, profile, partners = [r["json"]["domain"] for r in transport.requests]
    assert ["company_ids", "in", [2]] in chart
    assert ["company_id", "=", 2] in moves
    assert ["company_id", "=", 2] in lines
    assert profile == [["id", "=", 2]]
    assert partners[:4] == ["|", ["company_id", "=", False], ["company_id", "=", 2], ["customer_rank", ">", 0]]


def test_two_companies_in_one_database_do_not_leak_into_each_other():
    """The scope decides what is returned, so company 2 never sees company 1's books."""

    def handler(method, url, headers, body):
        company = body["domain"][0][2] if body.get("domain") else None
        rows = [{"id": 10, "name": "JE-A", "company_id": [1, "Acme Egypt"]},
                {"id": 20, "name": "JE-B", "company_id": [2, "Acme Gulf"]}]
        return Response(200, [row for row in rows if company in (None, row["company_id"][0])])

    egypt = adapter(json2(handler), company_id=1)
    gulf = adapter(json2(handler), company_id=2)

    assert [r["id"] for r in egypt.get_transactions().payload] == [10]
    assert [r["id"] for r in gulf.get_transactions().payload] == [20]


def test_a_draft_is_written_into_the_scoped_company_and_nowhere_else():
    seen = {}

    def handler(method, url, headers, body):
        if url.endswith("/account.move/create"):
            seen.update(body["vals_list"][0])
            return Response(200, [42])
        return Response(200, [{"id": 42, "name": "JE/1", "state": "draft"}])

    result = adapter(json2(handler), company_id=2).create_draft_journal(
        journal={"line_ids": [[0, 0, {"account_id": 1, "debit": 10}]]}
    )
    assert result.execution_status == "succeeded"
    assert seen["company_id"] == 2


def test_a_journal_in_another_company_is_refused():
    transport = json2(lambda m, u, h, b: Response(200, [{"id": 42, "name": "JE/1", "state": "draft"}]))
    result = adapter(transport, company_id=1).create_draft_journal(
        journal={"company_id": 2, "line_ids": [[0, 0, {"account_id": 1, "debit": 10}]]}
    )
    assert result.execution_status == "failed"
    assert "refusing to write into company 2" in result.error


def test_a_status_read_of_another_company_s_entry_is_refused():
    def handler(method, url, headers, body):
        return Response(200, [{"id": 42, "name": "JE/1", "state": "draft", "company_id": [2, "Gulf"]}])

    result = adapter(json2(handler), company_id=1).get_transaction_status("42")
    assert result.execution_status == "failed"
    assert "belongs to company 2" in result.error
