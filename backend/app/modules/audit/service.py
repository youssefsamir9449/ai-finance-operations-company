"""Audit trail (ACOS-001 Module ACOS-10). Material changes must be recorded."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.modules.audit.models import AuditEvent


def record(
    session: Session,
    *,
    event_type: str,
    entity_type: str,
    entity_id: str | uuid.UUID | None = None,
    tenant_id: uuid.UUID | None = None,
    actor_user_id: uuid.UUID | None = None,
    summary: str | None = None,
    payload: dict | None = None,
) -> AuditEvent:
    event = AuditEvent(
        event_type=event_type,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        tenant_id=tenant_id,
        actor_user_id=actor_user_id,
        summary=summary,
        payload=payload,
    )
    session.add(event)
    session.flush()
    return event
