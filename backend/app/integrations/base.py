"""The normalized adapter interface TIS-001 Part 13.2 specifies.

Every operation returns the same structured result: which external system, the
external record id, the local reference, the execution status, the error
information and the synchronization timestamp. A provider that cannot perform an
operation says so with :class:`UnsupportedOperation`; it never returns an empty
result that reads as "nothing there".
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Protocol, runtime_checkable


class Capability(str, enum.Enum):
    """The standardized operations Part 13.1 lists, and 13.2 normalizes."""

    VERIFY_CONNECTION = "verify_connection"
    COMPANY_PROFILE = "get_company_profile"
    CHART_OF_ACCOUNTS = "get_chart_of_accounts"
    SUPPLIERS = "get_suppliers"
    CUSTOMERS = "get_customers"
    TRANSACTIONS = "get_transactions"
    BANK_TRANSACTIONS = "get_bank_transactions"
    DRAFT_JOURNAL = "create_draft_journal"
    TRANSACTION_STATUS = "get_transaction_status"
    REFRESH_CREDENTIALS = "refresh_credentials"


class OperationStatus(str, enum.Enum):
    OK = "ok"
    FAILED = "failed"
    UNSUPPORTED = "unsupported"


class UnsupportedOperation(RuntimeError):
    """The provider does not offer this operation for this connection."""

    def __init__(self, provider: str, capability: Capability) -> None:
        super().__init__(f"{provider} does not support {capability.value}")
        self.provider = provider
        self.capability = capability


@dataclass(frozen=True)
class AdapterResult:
    """Part 13.2's structured result, with the fields it names and no others."""

    external_system: str
    status: OperationStatus
    external_record_id: str | None = None
    local_reference: str | None = None
    error: str | None = None
    synchronized_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    data: Any = None

    def __post_init__(self) -> None:
        if self.status is OperationStatus.FAILED and not self.error:
            raise ValueError("a failed result must carry error information")
        if self.status is OperationStatus.OK and self.error:
            raise ValueError("an ok result cannot carry an error")

    @classmethod
    def ok(
        cls,
        external_system: str,
        *,
        data: Any = None,
        external_record_id: str | None = None,
        local_reference: str | None = None,
    ) -> AdapterResult:
        return cls(
            external_system=external_system,
            status=OperationStatus.OK,
            data=data,
            external_record_id=external_record_id,
            local_reference=local_reference,
        )

    @classmethod
    def failed(cls, external_system: str, error: str) -> AdapterResult:
        return cls(external_system=external_system, status=OperationStatus.FAILED, error=error)


@runtime_checkable
class IntegrationAdapter(Protocol):
    """One adapter per provider. ``provider_code`` is stable and used as the key."""

    provider_code: str

    def capabilities(self) -> frozenset[Capability]: ...

    def supports(self, capability: Capability) -> bool: ...

    def connect(self) -> AdapterResult: ...

    def verify_connection(self) -> AdapterResult: ...

    def get_company_profile(self) -> AdapterResult: ...

    def get_chart_of_accounts(self) -> AdapterResult: ...

    def get_suppliers(self) -> AdapterResult: ...

    def get_customers(self) -> AdapterResult: ...

    def get_transactions(self) -> AdapterResult: ...

    def get_bank_transactions(self) -> AdapterResult: ...

    def create_draft_journal(self, journal: dict[str, Any]) -> AdapterResult: ...

    def get_transaction_status(self, external_record_id: str) -> AdapterResult: ...

    def refresh_credentials(self) -> AdapterResult: ...
