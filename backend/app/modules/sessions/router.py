"""Agent conversation sessions (TIS-001 Part 11.5).

A session is multi-turn context and nothing else: it does not carry a task's
status, an approval's outcome or a transaction. Closing is forward only, and a
closed session takes no new turns, so a conversation cannot be extended after
the record says it ended.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import ensure_tenant_access, require
from app.core.exceptions import Conflict, NotFound, ValidationFailure
from app.modules.audit import service as audit
from app.modules.clients.policy import ensure_client_may_hold_business_data
from app.modules.identity.provider import Principal
from app.modules.sessions.models import AgentSession, AgentSessionTurn
from app.modules.sessions import retention
from app.modules.sessions.content_store import ContentUnavailable, get_content_store
from app.modules.sessions.crypto import DecryptionFailed, get_cipher
from app.modules.sessions.sanitize import sanitize
from app.modules.sessions.schemas import (
    AgentSessionCreate,
    AgentSessionDetailOut,
    AgentSessionOut,
    AgentSessionTurnCreate,
    AgentSessionTurnOut,
)

router = APIRouter(tags=["sessions"])


def _get(db: Session, principal: Principal, session_id: uuid.UUID) -> AgentSession:
    record = db.get(AgentSession, session_id)
    if record is None:
        raise NotFound("agent session not found")
    ensure_tenant_access(principal, record.client_id)
    return record


def _stored_content(session_id, text: str) -> tuple[str | None, str | None]:
    """What the row keeps: the text, ciphertext, or a store reference.

    A content store wins when one is configured, because then the bytes never
    enter the database at all. Without one, the older seam still encrypts in the
    row when a key provider is set, and with neither the text is stored as it
    always was. Off by default in both cases.
    """
    store = get_content_store()
    if store is not None:
        return None, store.put(session_id, text)
    cipher = get_cipher()
    if cipher is not None:
        return cipher.encrypt(session_id, text), None
    return text, None


def _readable_content(turn: AgentSessionTurn) -> str:
    """Read the content back from wherever the row says it is.

    A missing object, a destroyed key or a store that is no longer configured is
    a stated failure, not a silent blank: the reader is told the content is
    unavailable and why.
    """
    if turn.content_ref:
        store = get_content_store()
        if store is None:
            return "[unavailable: this turn's content is in a store this deployment is not configured for]"
        try:
            return store.get(turn.session_id, turn.content_ref)
        except ContentUnavailable:
            return "[unavailable: this turn's content is no longer in the store]"
    if turn.content is None:
        return ""
    cipher = get_cipher()
    if cipher is None or not turn.content.startswith("v1:AES-256-GCM:"):
        return turn.content
    try:
        return cipher.decrypt(turn.session_id, turn.content)
    except DecryptionFailed:
        return "[unreadable: the ciphertext did not authenticate]"


def _turn_out(turn: AgentSessionTurn) -> AgentSessionTurnOut:
    return AgentSessionTurnOut(
        id=turn.id,
        session_id=turn.session_id,
        sequence=turn.sequence,
        speaker=turn.speaker,
        content=_readable_content(turn),
        tool_name=turn.tool_name,
        outcome_summary=turn.outcome_summary,
        error_code=turn.error_code,
        created_at=turn.created_at,
        updated_at=turn.created_at,
    )


def _out(record: AgentSession) -> AgentSessionOut:
    return AgentSessionOut(
        id=record.id,
        client_id=record.client_id,
        agent_role_id=record.agent_role_id,
        agent_version_id=record.agent_version_id,
        agent_instance_id=record.agent_instance_id,
        task_id=record.task_id,
        workflow_run_id=record.workflow_run_id,
        status=record.status,
        turn_count=record.turn_count,
        context_turn_limit=record.context_turn_limit,
        opened_by=record.opened_by,
        opened_at=record.opened_at,
        closed_at=record.closed_at,
        content_purged_at=record.content_purged_at,
        metadata_expires_at=record.metadata_expires_at,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.post("/agent-sessions", response_model=AgentSessionOut, status_code=201)
def open_session(
    payload: AgentSessionCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> AgentSessionOut:
    from app.modules.agents.models import AgentInstance, AgentRole, AgentVersion
    from app.modules.clients.models import Client

    if db.get(AgentRole, payload.agent_role_id) is None:
        raise NotFound("agent role not found")
    if payload.client_id is not None and db.get(Client, payload.client_id) is None:
        raise NotFound("client not found")
    if payload.agent_version_id is not None:
        version = db.get(AgentVersion, payload.agent_version_id)
        if version is None or version.agent_role_id != payload.agent_role_id:
            raise ValidationFailure("agent version does not belong to that agent role")
    ensure_tenant_access(principal, payload.client_id)
    if payload.agent_instance_id is not None:
        # An instance belongs to one role and one tenant. A session that names
        # another tenant's instance would put this conversation's context under
        # an agent that is not this client's, so the two have to agree here.
        instance = db.get(AgentInstance, payload.agent_instance_id)
        if instance is None:
            raise NotFound("agent instance not found")
        if instance.client_id != payload.client_id:
            raise ValidationFailure(
                "agent instance belongs to a different client",
                details={"agent_instance_id": str(instance.id), "client_id": str(payload.client_id)},
            )
        if instance.agent_role_id != payload.agent_role_id:
            raise ValidationFailure(
                "agent instance does not host that agent role",
                details={"agent_instance_id": str(instance.id), "agent_role_id": str(payload.agent_role_id)},
            )

    ensure_client_may_hold_business_data(db, payload.client_id, what="an agent session")
    record = AgentSession(
        client_id=payload.client_id,
        agent_role_id=payload.agent_role_id,
        agent_version_id=payload.agent_version_id,
        agent_instance_id=payload.agent_instance_id,
        task_id=payload.task_id,
        workflow_run_id=payload.workflow_run_id,
        status="open",
        turn_count=0,
        context_turn_limit=payload.context_turn_limit,
        opened_by=principal.user_id,
    )
    db.add(record)
    db.flush()
    audit.record(
        db,
        event_type="agent_session.opened",
        entity_type="agent_session",
        entity_id=record.id,
        tenant_id=payload.client_id,
        actor_user_id=principal.user_id,
        summary="agent session opened",
    )
    return _out(record)


@router.get("/agent-sessions", response_model=list[AgentSessionOut])
def list_sessions(
    client_id: uuid.UUID | None = Query(default=None),
    agent_role_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:read")),
) -> list[AgentSessionOut]:
    statement = select(AgentSession).order_by(AgentSession.created_at.desc())
    if client_id is not None:
        ensure_tenant_access(principal, client_id)
        statement = statement.where(AgentSession.client_id == client_id)
    if agent_role_id is not None:
        statement = statement.where(AgentSession.agent_role_id == agent_role_id)
    return [_out(row) for row in db.execute(statement).scalars()]


@router.get("/agent-sessions/{session_id}", response_model=AgentSessionDetailOut)
def get_session(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:read")),
) -> AgentSessionDetailOut:
    record = _get(db, principal, session_id)
    turns = db.execute(
        select(AgentSessionTurn)
        .where(AgentSessionTurn.session_id == record.id)
        .order_by(AgentSessionTurn.sequence)
    ).scalars()
    detail = AgentSessionDetailOut(**_out(record).model_dump(), turns=[_turn_out(t) for t in turns])
    return detail


@router.post("/agent-sessions/{session_id}/turns", response_model=AgentSessionTurnOut, status_code=201)
def append_turn(
    session_id: uuid.UUID,
    payload: AgentSessionTurnCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> AgentSessionTurnOut:
    # The row lock keeps two writers from claiming the same sequence number.
    record = db.execute(
        select(AgentSession).where(AgentSession.id == session_id).with_for_update()
    ).scalar_one_or_none()
    if record is None:
        raise NotFound("agent session not found")
    ensure_tenant_access(principal, record.client_id)
    if record.status != "open":
        raise Conflict("session is closed; a closed session takes no new turns")

    highest = db.execute(
        select(func.coalesce(func.max(AgentSessionTurn.sequence), 0)).where(
            AgentSessionTurn.session_id == record.id
        )
    ).scalar_one()
    # Central write-time sanitization (founder decision 2026-12-09): nothing is
    # stored in a transcript before it passes through here. An agent that skips
    # this is not a policy problem to review later; there is no other door.
    #
    # Fail closed: if the sanitizer itself fails, the content is not stored at all,
    # the failure is recorded without the text, and the caller is told the write
    # was refused. A finished task is never a reason to store the raw content.
    try:
        sanitized = sanitize(payload.content)
    except Exception:  # noqa: BLE001 - any failure here must refuse the write
        audit.record(
            db,
            event_type="agent_session_turn.redaction_failed",
            entity_type="agent_session",
            entity_id=record.id,
            tenant_id=record.client_id,
            actor_user_id=principal.user_id,
            summary="sanitization failed; the turn was refused and nothing was stored",
            payload={"reason": "sanitizer_error", "speaker": payload.speaker},
        )
        db.commit()
        raise ValidationFailure(
            "the content could not be sanitized, so it was not stored; nothing was written",
            details={"session_id": str(record.id)},
        ) from None
    stored_content, stored_ref = _stored_content(record.id, sanitized.text)
    turn = AgentSessionTurn(
        session_id=record.id,
        sequence=int(highest) + 1,
        speaker=payload.speaker,
        content=stored_content,
        content_ref=stored_ref,
        # The tool fields outlive the content, so they are sanitized the same way.
        tool_name=payload.tool_name,
        outcome_summary=(sanitize(payload.outcome_summary).text if payload.outcome_summary else None),
        error_code=payload.error_code,
    )
    db.add(turn)
    record.turn_count = int(highest) + 1
    db.flush()
    if sanitized.changed:
        audit.record(
            db,
            event_type="agent_session_turn.sanitized",
            entity_type="agent_session_turn",
            entity_id=turn.id,
            tenant_id=record.client_id,
            actor_user_id=principal.user_id,
            summary="session turn content was redacted or truncated before storage",
            payload={"findings": sanitized.findings, "truncated": sanitized.truncated},
        )
    return _turn_out(turn)


@router.post("/agent-sessions/{session_id}/close", response_model=AgentSessionOut)
def close_session(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> AgentSessionOut:
    record = _get(db, principal, session_id)
    if record.status == "closed":
        raise Conflict("session is already closed")
    record.status = "closed"
    record.closed_at = datetime.now(timezone.utc)
    db.flush()
    audit.record(
        db,
        event_type="agent_session.closed",
        entity_type="agent_session",
        entity_id=record.id,
        tenant_id=record.client_id,
        actor_user_id=principal.user_id,
        summary="agent session closed",
    )
    return _out(record)


@router.post("/agent-sessions/retention/purge")
def purge_session_content(
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> dict:
    """Delete the content of every session past its thirty days.

    The operational half of the retention policy (founder decision 2026-12-09).
    Content goes; the metadata row stays, and it never held the content.
    """
    if not principal.is_founder:
        raise ValidationFailure("retention runs are a founder action")
    result = retention.purge_due(db)
    db.commit()
    return {
        "sessions_purged": len(result.sessions),
        "turns_deleted": result.turns_deleted,
        "metadata_written": result.metadata_written,
    }


@router.post("/agent-sessions/retention/expire-metadata")
def expire_session_metadata(
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("agent:controlled_write")),
) -> dict:
    """Delete metadata rows past their twelve months."""
    if not principal.is_founder:
        raise ValidationFailure("retention runs are a founder action")
    deleted = retention.expire_metadata(db)
    db.commit()
    return {"metadata_deleted": deleted}
