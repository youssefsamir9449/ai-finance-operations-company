"""The client-data rule, in one place, applied to the records that hang off a client.

Founder decision 2026-12-09: real client data stays disabled until the Egyptian
data-protection review is done. The gate on ``POST /clients`` was the first half
of that rule and it is not enough on its own, because the flag can be switched on
and back off, and a client created while it was on keeps existing. Every record
that carries a client's business content then has to ask the same question again.

So the rule lives here rather than being repeated in each router: a client may
hold business records only when its classification is synthetic, or when real
data has been explicitly allowed. Anything else is a refusal, and the refusal
names the client so the caller knows which record caused it.

Enforcement is in the service layer, not the UI, which is what the blueprint
asks for: a caller that reaches the API directly gets the same refusal as the one
that goes through a screen.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import RuleViolation
from app.modules.clients.models import Client

SYNTHETIC = "synthetic"


def client_may_hold_business_data(client: Client, allow_real: bool | None = None) -> bool:
    """Is this client allowed to own documents, drafts and sessions right now?"""
    allow_real = settings.allow_real_client_data if allow_real is None else allow_real
    if allow_real:
        return True
    return (client.data_classification or "") == SYNTHETIC


def ensure_client_may_hold_business_data(
    db: Session, client_id: uuid.UUID | None, *, what: str = "this record"
) -> None:
    """Refuse to attach business content to a client that may not hold it.

    A record with no client (a corporate-level draft, for instance) has no client
    rule to break and is left alone.
    """
    if client_id is None:
        return
    client = db.get(Client, client_id)
    if client is None:
        # A missing client is a different failure, and the caller's own lookup
        # reports it. Silence here would hide a real problem behind this rule.
        return
    if client_may_hold_business_data(client):
        return
    raise RuleViolation(
        f"real client data is not allowed yet: {what} cannot be attached to a client "
        "that is not marked data_classification=synthetic while real client data is off",
        details={
            "client_id": str(client.id),
            "data_classification": client.data_classification,
        },
    )
