"""The normalized accounting adapter interface (TIS-001 Part 13.2).

Every operation returns the same structured result: external system, external
record id, local reference, execution status, error information and a
synchronization timestamp. Providers differ, so an adapter also declares which
operations it actually supports: Part 13.1 says the application must not assume
every provider supports the same operations, and a call to an unsupported one is
refused by name rather than failing somewhere inside a provider client.

No adapter is configured. Nothing here talks to QuickBooks, Xero, Zoho, Odoo or
anything else, and no credential exists to do so.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Protocol, runtime_checkable

OPERATIONS = (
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


@dataclass
class AdapterResult:
    """One structured answer, whatever the operation was."""

    external_system: str
    execution_status: str  # succeeded | failed | not_supported
    external_record_id: str | None = None
    local_reference: uuid.UUID | None = None
    error: str | None = None
    payload: Any = None
    synchronized_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def unsupported(cls, external_system: str, operation: str) -> "AdapterResult":
        return cls(
            external_system=external_system,
            execution_status="not_supported",
            error=f"{external_system} does not support {operation}",
        )


@runtime_checkable
class AccountingAdapter(Protocol):
    external_system: str
    capabilities: frozenset[str]

    def connect(self, **kwargs: Any) -> AdapterResult: ...
    def verify_connection(self) -> AdapterResult: ...
    def get_company_profile(self) -> AdapterResult: ...
    def get_chart_of_accounts(self) -> AdapterResult: ...
    def get_suppliers(self) -> AdapterResult: ...
    def get_customers(self) -> AdapterResult: ...
    def get_transactions(self, **kwargs: Any) -> AdapterResult: ...
    def get_bank_transactions(self, **kwargs: Any) -> AdapterResult: ...
    def create_draft_journal(self, **kwargs: Any) -> AdapterResult: ...
    def get_transaction_status(self, external_record_id: str) -> AdapterResult: ...
    def refresh_credentials(self) -> AdapterResult: ...


def call(adapter: AccountingAdapter, operation: str, **kwargs: Any) -> AdapterResult:
    """Run one operation, refusing the ones the provider does not offer."""
    if operation not in OPERATIONS:
        raise ValueError(f"unknown adapter operation: {operation}")
    if operation not in adapter.capabilities:
        return AdapterResult.unsupported(adapter.external_system, operation)
    return getattr(adapter, operation)(**kwargs)
