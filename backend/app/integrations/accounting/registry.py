"""Which accounting adapters this deployment can actually reach.

Empty, deliberately: no provider is connected, no credential is stored, and no
call has ever been made. A provider name that is not registered is refused with
503 rather than pretending an integration exists.
"""
from __future__ import annotations

from typing import Callable

from app.core.exceptions import DomainError
from app.integrations.accounting.base import OPERATIONS, AccountingAdapter


class AdapterUnavailable(DomainError):
    status_code = 503
    code = "ADAPTER_UNAVAILABLE"


_ADAPTERS: dict[str, Callable[[], AccountingAdapter]] = {}


def register(name: str, factory: Callable[[], AccountingAdapter]) -> None:
    """Register one provider. A capability the specification does not name is refused."""
    probe = factory()
    unknown = sorted(set(probe.capabilities) - set(OPERATIONS))
    if unknown:
        raise ValueError(
            f"{name} declares capabilities the specification does not define: {', '.join(unknown)}"
        )
    _ADAPTERS[name] = factory


def unregister(name: str) -> None:
    _ADAPTERS.pop(name, None)


def configured() -> list[str]:
    return sorted(_ADAPTERS)


def get(name: str) -> AccountingAdapter:
    factory = _ADAPTERS.get(name)
    if factory is None:
        raise AdapterUnavailable(
            f"no accounting adapter is configured for {name}",
            details={"configured": configured()},
        )
    return factory()
