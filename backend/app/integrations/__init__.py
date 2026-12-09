"""Provider-neutral integration adapters (TIS-001 Part 13).

One interface, defined in :mod:`app.integrations.accounting.base` and used by the
integration router. Part 13.1 names QuickBooks Online, Xero, Zoho Books and Odoo
as candidates and says plainly that capabilities vary by provider and
subscription, so each adapter declares the operations it supports and an
operation it does not support is refused by name instead of returning an empty
success.

Adapters talk to a provider only through :class:`app.integrations.transport.Transport`,
which is what lets their behaviour be tested against canned responses and what
keeps "no live connection" true in this suite.
"""
from app.integrations.accounting.base import (
    OPERATIONS,
    AccountingAdapter,
    AdapterResult,
    call,
)
from app.integrations.transport import Response, Transport, TransportError

__all__ = [
    "OPERATIONS",
    "AccountingAdapter",
    "AdapterResult",
    "Response",
    "Transport",
    "TransportError",
    "call",
]
