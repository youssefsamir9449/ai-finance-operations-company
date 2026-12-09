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


def record_security_event(
    *,
    event_type: str,
    summary: str,
    payload: dict | None = None,
    actor_user_id: uuid.UUID | None = None,
    tenant_id: uuid.UUID | None = None,
) -> None:
    """Record a security event on its own transaction (TIS-001 Part 14.5).

    A refused request rolls the request transaction back, so a denial has to
    commit independently or the record disappears with the failure it describes.
    Nothing here may raise into the caller: a failed audit write must not change
    the response the caller already earned.
    """
    from app.core.database import apply_scope, get_engine, session_factory

    session = session_factory(get_engine())()
    try:
        apply_scope(session, tenant_id, tenant_id is None)
        record(
            session,
            event_type=event_type,
            entity_type="security",
            tenant_id=tenant_id,
            actor_user_id=actor_user_id,
            summary=summary,
            payload=payload,
        )
        session.commit()
    except Exception:  # noqa: BLE001 - the audit trail must never mask the response
        session.rollback()
    finally:
        session.close()
