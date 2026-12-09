"""Session retention: delete the content, keep the facts about the session.

Founder decision 2026-12-09, Part 11.6. Two clocks, and neither is optional:

* thirty days after a session opened, its content is deleted for good. Turns,
  tool arguments and tool results all live in ``core.agent_session_turns``, so
  deleting those rows is what deletes the content; nothing is copied anywhere
  first except the short, content-free facts listed below.
* twelve months after the purge, the metadata row is deleted too.

The metadata row is written at purge time, from the session record and from the
tool fields on the turns, and it has no column that could hold transcript text,
document text or a secret. That is the whole point of it being a separate table
rather than a set of nullable columns on the session.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.audit import service as audit
from app.modules.sessions.content_store import get_content_store
from app.modules.sessions.crypto import get_cipher
from app.modules.sessions.models import AgentSession, AgentSessionMetadata, AgentSessionTurn

CONTENT_RETENTION_DAYS = 30
METADATA_RETENTION_DAYS = 365


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class PurgeResult:
    sessions: list[uuid.UUID] = field(default_factory=list)
    turns_deleted: int = 0
    metadata_written: int = 0
    objects_destroyed: int = 0


def content_due_at(session: AgentSession) -> datetime:
    """Thirty days from the moment the session opened."""
    opened = session.opened_at or session.created_at or _utcnow()
    return opened + timedelta(days=CONTENT_RETENTION_DAYS)


def _tool_summary(turns: list[AgentSessionTurn]) -> list[dict]:
    """Tool names and how they ended. Never arguments, never results."""
    summary: list[dict] = []
    for turn in turns:
        if not turn.tool_name:
            continue
        entry = {"tool": turn.tool_name}
        if turn.outcome_summary:
            entry["outcome"] = turn.outcome_summary
        if turn.error_code:
            entry["error_code"] = turn.error_code
        summary.append(entry)
    return summary


def purge_session(db: Session, session: AgentSession, *, now: datetime | None = None) -> PurgeResult:
    """Delete one session's content and keep its metadata.

    Idempotent: a session already purged is left alone, so a re-run of the job
    cannot double-count or fail.
    """
    now = now or _utcnow()
    result = PurgeResult()
    if session.content_purged_at is not None:
        return result

    turns = list(
        db.execute(
            select(AgentSessionTurn)
            .where(AgentSessionTurn.session_id == session.id)
            .order_by(AgentSessionTurn.sequence)
        ).scalars()
    )

    existing = db.get(AgentSessionMetadata, session.id)
    if existing is None:
        db.add(
            AgentSessionMetadata(
                session_id=session.id,
                client_id=session.client_id,
                agent_role_id=session.agent_role_id,
                agent_version_id=session.agent_version_id,
                agent_instance_id=session.agent_instance_id,
                model=None,
                task_id=session.task_id,
                workflow_run_id=session.workflow_run_id,
                started_at=session.opened_at or session.created_at,
                ended_at=session.closed_at,
                execution_status=session.status,
                tool_calls=_tool_summary(turns),
                content_purged_at=now,
                expires_at=now + timedelta(days=METADATA_RETENTION_DAYS),
                created_at=now,
            )
        )
        result.metadata_written = 1

    # With a content store configured, the purge deletes the object and destroys
    # its key in one call, before the rows that reference it go. A reference left
    # behind would be a dangling pointer; an object left behind would be the
    # content surviving its own retention.
    store = get_content_store()
    if store is not None:
        for turn in turns:
            if turn.content_ref and store.destroy(session.id, turn.content_ref):
                result.objects_destroyed += 1

    deleted = db.execute(
        delete(AgentSessionTurn).where(AgentSessionTurn.session_id == session.id)
    ).rowcount or 0
    result.turns_deleted = int(deleted)

    session.content_purged_at = now
    session.metadata_expires_at = now + timedelta(days=METADATA_RETENTION_DAYS)

    # Crypto-erasure, when a key provider is configured: every copy of this
    # session's content, including copies in a database backup, becomes unreadable
    # the moment the key is gone. With no provider configured there is nothing to
    # destroy, and the deletion above is the whole story.
    cipher = get_cipher()
    key_destroyed = cipher.destroy_session_key(session.id) if cipher is not None else None

    audit.record(
        db,
        event_type="agent_session.content_purged",
        entity_type="agent_session",
        entity_id=session.id,
        tenant_id=session.client_id,
        actor_user_id=None,
        summary="session content deleted under the 30-day retention policy",
        payload={
            "turns_deleted": result.turns_deleted,
            "opened_at": (session.opened_at or session.created_at or now).isoformat(),
            "purged_at": now.isoformat(),
            "key_destroyed": key_destroyed,
            "objects_destroyed": result.objects_destroyed,
        },
    )
    result.sessions.append(session.id)
    db.flush()
    return result


def purge_due(db: Session, *, now: datetime | None = None, limit: int = 500) -> PurgeResult:
    """Purge every session whose content is past its thirty days."""
    now = now or _utcnow()
    cutoff = now - timedelta(days=CONTENT_RETENTION_DAYS)
    due = list(
        db.execute(
            select(AgentSession)
            .where(
                AgentSession.content_purged_at.is_(None),
                AgentSession.opened_at.is_not(None),
                AgentSession.opened_at <= cutoff,
            )
            .order_by(AgentSession.opened_at)
            .limit(limit)
        ).scalars()
    )
    total = PurgeResult()
    for session in due:
        result = purge_session(db, session, now=now)
        total.sessions.extend(result.sessions)
        total.turns_deleted += result.turns_deleted
        total.metadata_written += result.metadata_written
        total.objects_destroyed += result.objects_destroyed
    return total


def expire_metadata(db: Session, *, now: datetime | None = None) -> int:
    """Delete metadata rows past their twelve months. Returns how many went."""
    now = now or _utcnow()
    deleted = db.execute(
        delete(AgentSessionMetadata).where(AgentSessionMetadata.expires_at <= now)
    ).rowcount or 0
    return int(deleted)
