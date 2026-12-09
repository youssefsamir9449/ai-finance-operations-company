"""Provider-neutral integration adapters (TIS-001 Part 13).

The framework is here; no provider adapter is written yet. Part 13.1 names
QuickBooks Online, Xero, Zoho Books and Odoo as candidates and says plainly that
capabilities vary by provider and subscription, so the interface carries a
capability list per adapter and an adapter refuses an operation it does not
support instead of returning an empty success.
"""
from app.integrations.base import (
    AdapterResult,
    Capability,
    IntegrationAdapter,
    OperationStatus,
    UnsupportedOperation,
)
from app.integrations.registry import registry

__all__ = [
    "AdapterResult",
    "Capability",
    "IntegrationAdapter",
    "OperationStatus",
    "UnsupportedOperation",
    "registry",
]
