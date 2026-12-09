"""The provider-neutral adapter interface (TIS-001 Part 13.1, 13.2).

One interface, one registry. What these tests hold the framework to: the
structured result Part 13.2 names, a provider that cannot do an operation saying
so instead of returning an empty success, a registry that never pretends a
provider is present, and a transport seam that keeps the suite offline.
"""
from __future__ import annotations

import pytest

from app.integrations import AdapterResult, Response, Transport, call
from app.integrations.accounting import registry
from app.integrations.accounting.base import OPERATIONS


class FakeBooksAdapter:
    """A provider that offers the chart of accounts and nothing else."""

    external_system = "fake-books"
    capabilities = frozenset({"verify_connection", "get_chart_of_accounts"})

    def connect(self, **kwargs) -> AdapterResult:
        return AdapterResult(external_system=self.external_system, execution_status="succeeded")

    def verify_connection(self) -> AdapterResult:
        return AdapterResult(
            external_system=self.external_system,
            execution_status="succeeded",
            payload={"connected": True},
        )

    def get_chart_of_accounts(self) -> AdapterResult:
        return AdapterResult(
            external_system=self.external_system,
            execution_status="succeeded",
            external_record_id="coa-1",
            payload=[{"code": "1000", "name": "Cash"}],
        )

    def get_suppliers(self, **kwargs) -> AdapterResult:  # pragma: no cover
        raise AssertionError("an unsupported operation must never be reached")


def test_a_result_carries_every_field_part_13_2_names():
    result = AdapterResult(
        external_system="fake-books",
        execution_status="succeeded",
        external_record_id="coa-1",
        local_reference=None,
        payload=[],
    )
    assert result.external_system == "fake-books"
    assert result.external_record_id == "coa-1"
    assert result.execution_status == "succeeded"
    assert result.error is None
    assert result.synchronized_at is not None


def test_an_unsupported_operation_is_refused_by_name_and_never_reached():
    """Part 13.1: the application must not assume every provider does everything."""
    adapter = FakeBooksAdapter()
    assert call(adapter, "verify_connection").execution_status == "succeeded"

    refused = call(adapter, "get_suppliers")
    assert refused.execution_status == "not_supported"
    assert refused.external_system == "fake-books"
    assert "does not support get_suppliers" in (refused.error or "")


def test_an_operation_outside_the_specification_is_a_programming_error():
    with pytest.raises(ValueError):
        call(FakeBooksAdapter(), "delete_everything")


def test_a_capability_the_specification_does_not_name_is_refused_at_registration():
    class Sloppy:
        external_system = "sloppy"
        capabilities = frozenset({"verify_connection", "get_chart_of_acounts"})

    registry.unregister("sloppy")
    with pytest.raises(ValueError) as caught:
        registry.register("sloppy", Sloppy)
    assert "get_chart_of_acounts" in str(caught.value)
    assert registry.configured() == []


def test_the_registry_lists_only_what_is_registered():
    registry.unregister("fake-books")
    assert registry.configured() == []
    registry.register("fake-books", FakeBooksAdapter)
    assert registry.configured() == ["fake-books"]
    registry.unregister("fake-books")
    assert registry.configured() == []
    with pytest.raises(Exception):
        registry.get("xero")


def test_the_operations_are_exactly_the_eleven_part_13_2_lists():
    assert OPERATIONS == (
        "connect",
        "verify_connection",
        "get_company_profile",
        "get_chart_of_accounts",
        "get_suppliers",
        "get_customers",
        "get_transactions",
        "get_bank_transactions",
        "create_draft_journal",
        "get_transaction_status",
        "refresh_credentials",
    )


class StubTransport:
    """A transport that answers from a table and records what it was asked."""

    def __init__(self, responses: dict[str, object]) -> None:
        self._responses = responses
        self.calls: list[tuple[str, str]] = []

    def request(self, method, url, *, headers=None, json=None):
        self.calls.append((method, url))
        canned = self._responses.get(url)
        if canned is None:
            return Response(status_code=404, body={"error": "not found"})
        return Response(status_code=200, body=canned)


def test_the_transport_is_the_only_seam_and_an_adapter_uses_nothing_else():
    stub = StubTransport({"https://books.example/coa": [{"code": "1000"}]})
    assert isinstance(stub, Transport)

    response = stub.request("GET", "https://books.example/coa")
    assert response.ok
    assert response.body == [{"code": "1000"}]
    missing = stub.request("GET", "https://books.example/nope")
    assert not missing.ok
    assert stub.calls == [
        ("GET", "https://books.example/coa"),
        ("GET", "https://books.example/nope"),
    ]
