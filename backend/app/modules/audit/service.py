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
    actor_agent_role_id: uuid.UUID | None = None,
    summary: str | None = None,
    payload: dict | None = None,
    correlation_id: uuid.UUID | None = None,
) -> AuditEvent:
    """Record one audit event. Callers pass the actor they know; the table stores
    a single actor_type/actor_id pair, as DBI-001 Part 15.1 states."""
    if actor_agent_role_id is not None:
        actor_type, actor_id = "agent_role", actor_agent_role_id
    else:
        actor_type, actor_id = "user", actor_user_id
    event = AuditEvent(
        event_type=event_type,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        tenant_id=tenant_id,
        scope_type="client" if tenant_id is not None else "organization",
        client_id=tenant_id,
        actor_type=actor_type,
        actor_id=actor_id,
        summary=summary,
        event_payload=payload,
        correlation_id=correlation_id,
    )
    session.add(event)
    session.flush()
    return event
