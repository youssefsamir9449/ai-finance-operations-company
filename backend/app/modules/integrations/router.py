"""Integration surfaces: what is actually connected, and what is not.

TIS-001 Part 13.2 asks for a normalized accounting adapter interface. The
interface exists (``app.integrations.accounting``); no provider is configured,
so these endpoints report the truth: an empty list, and a 503 for a provider that
was never connected.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.deps import require
from app.integrations.accounting import registry
from app.integrations.accounting.base import OPERATIONS, call
from app.modules.identity.provider import Principal

router = APIRouter(tags=["integrations"])


@router.get("/integrations/accounting/adapters")
def list_accounting_adapters(
    principal: Principal = Depends(require("client:read")),
) -> dict:
    """The adapters this deployment can reach. Empty until one is configured."""
    return {"configured": registry.configured(), "operations": list(OPERATIONS)}


@router.post("/integrations/accounting/{provider}/verify")
def verify_accounting_adapter(
    provider: str,
    principal: Principal = Depends(require("client:read")),
) -> dict:
    """Verify a provider connection.

    With nothing configured this refuses at 503 and names what is configured,
    rather than returning a cheerful result for a connection that does not exist.
    """
    adapter = registry.get(provider)
    result = call(adapter, "verify_connection")
    return {
        "external_system": result.external_system,
        "execution_status": result.execution_status,
        "error": result.error,
        "synchronized_at": result.synchronized_at,
    }
