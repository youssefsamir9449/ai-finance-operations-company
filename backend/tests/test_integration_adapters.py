"""The provider-neutral adapter interface (TIS-001 Part 13.1, 13.2).

No provider adapter exists yet, so these tests use a fake one. What they hold the
framework to: the structured result Part 13.2 names, a provider that cannot do an
operation saying so instead of returning an empty success, and a registry that
never pretends a provider is present.
"""
from __future__ import annotations

import pytest

from app.integrations import (
    AdapterResult,
    Capability,
    OperationStatus,
    UnsupportedOperation,
    registry,
)
from app.integrations.registry import AdapterRegistry


class FakeBooksAdapter:
    """Stands in for a provider that offers the chart of accounts and nothing else."""

    provider_code = "fake-books"

    def capabilities(self) -> frozenset[Capability]:
        return frozenset({Capability.CHART_OF_ACCOUNTS, Capability.VERIFY_CONNECTION})

    def supports(self, capability: Capability) -> bool:
        return capability in self.capabilities()

    def connect(self) -> AdapterResult:
        return AdapterResult.ok(self.provider_code)

    def verify_connection(self) -> AdapterResult:
        return AdapterResult.ok(self.provider_code, data={"connected": True})

    def get_chart_of_accounts(self) -> AdapterResult:
        return AdapterResult.ok(
            self.provider_code,
            data=[{"code": "1000", "name": "Cash"}],
            external_record_id="coa-1",
        )

    def get_company_profile(self) -> AdapterResult:
        raise UnsupportedOperation(self.provider_code, Capability.COMPANY_PROFILE)

    def get_suppliers(self) -> AdapterResult:
        raise UnsupportedOperation(self.provider_code, Capability.SUPPLIERS)

    def get_customers(self) -> AdapterResult:
        raise UnsupportedOperation(self.provider_code, Capability.CUSTOMERS)

    def get_transactions(self) -> AdapterResult:
        raise UnsupportedOperation(self.provider_code, Capability.TRANSACTIONS)

    def get_bank_transactions(self) -> AdapterResult:
        raise UnsupportedOperation(self.provider_code, Capability.BANK_TRANSACTIONS)

    def create_draft_journal(self, journal: dict) -> AdapterResult:
        raise UnsupportedOperation(self.provider_code, Capability.DRAFT_JOURNAL)

    def get_transaction_status(self, external_record_id: str) -> AdapterResult:
        raise UnsupportedOperation(self.provider_code, Capability.TRANSACTION_STATUS)

    def refresh_credentials(self) -> AdapterResult:
        raise UnsupportedOperation(self.provider_code, Capability.REFRESH_CREDENTIALS)


def test_a_result_carries_every_field_part_13_2_names():
    result = AdapterResult.ok(
        "fake-books", data=[], external_record_id="coa-1", local_reference="local-1"
    )
    assert result.external_system == "fake-books"
    assert result.external_record_id == "coa-1"
    assert result.local_reference == "local-1"
    assert result.status is OperationStatus.OK
    assert result.error is None
    assert result.synchronized_at is not None


def test_a_failed_result_must_say_what_went_wrong():
    with pytest.raises(ValueError):
        AdapterResult(external_system="fake-books", status=OperationStatus.FAILED)
    failed = AdapterResult.failed("fake-books", "the token expired")
    assert failed.error == "the token expired"


def test_an_ok_result_cannot_carry_an_error():
    with pytest.raises(ValueError):
        AdapterResult(
            external_system="fake-books", status=OperationStatus.OK, error="something"
        )


def test_an_unsupported_operation_is_refused_not_returned_empty():
    """Part 13.1: the application must not assume every provider does everything."""
    adapter = FakeBooksAdapter()
    assert adapter.supports(Capability.CHART_OF_ACCOUNTS)
    with pytest.raises(UnsupportedOperation) as caught:
        adapter.get_suppliers()
    assert caught.value.capability is Capability.SUPPLIERS
    assert caught.value.provider == "fake-books"


def test_the_registry_lists_only_what_is_registered():
    local = AdapterRegistry()
    assert local.codes() == []
    assert local.supporting(Capability.CHART_OF_ACCOUNTS) == []
    with pytest.raises(KeyError):
        local.get("xero")

    local.register(FakeBooksAdapter())
    assert local.codes() == ["fake-books"]
    assert local.supporting(Capability.CHART_OF_ACCOUNTS) == ["fake-books"]
    # A provider that does not offer suppliers does not appear for suppliers.
    assert local.supporting(Capability.SUPPLIERS) == []


def test_the_shared_registry_is_empty_until_a_provider_is_written():
    """No provider adapter is written yet, and the framework says so."""
    registry.clear()
    assert registry.codes() == []


class StubTransport:
    """A transport that answers from a table and records what it was asked."""

    def __init__(self, responses: dict[str, object]) -> None:
        self._responses = responses
        self.calls: list[tuple[str, str]] = []

    def request(self, method, url, *, headers=None, json=None):
        from app.integrations.transport import Response

        self.calls.append((method, url))
        canned = self._responses.get(url)
        if canned is None:
            return Response(status_code=404, body={"error": "not found"})
        return Response(status_code=200, body=canned)


def test_an_adapter_talks_through_the_transport_and_nothing_else():
    """The seam the provider adapters will use: canned responses, no socket."""
    from app.integrations.transport import Transport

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


def test_a_failed_http_call_becomes_a_failed_result_not_an_empty_success():
    """An adapter maps a bad response to a failed result with its error text."""
    stub = StubTransport({})
    response = stub.request("GET", "https://books.example/suppliers")
    result = (
        AdapterResult.ok("fake-books", data=response.body)
        if response.ok
        else AdapterResult.failed("fake-books", f"HTTP {response.status_code}")
    )
    assert result.status is OperationStatus.FAILED
    assert result.error == "HTTP 404"
