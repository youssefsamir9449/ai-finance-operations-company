"""Agent conversation sessions (TIS-001 Part 11.5).

A session holds multi-turn context only. Tasks, workflow status, approvals,
transactions and audit evidence stay in their own stores, which is why none of
those live here as a status or an amount.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin, utcnow

STATUSES = ("open", "closed")
SPEAKERS = ("agent", "user", "system", "tool")


class AgentSession(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "agent_sessions"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'closed')", name="ck_agent_session_status"),
        CheckConstraint("turn_count >= 0", name="ck_agent_session_turn_count"),
        CheckConstraint("context_turn_limit >= 0", name="ck_agent_session_context_turn_limit"),
        CheckConstraint(
            "(status = 'open' AND closed_at IS NULL) OR (status = 'closed' AND closed_at IS NOT NULL)",
            name="ck_agent_session_closed_at",
        ),
        {"schema": "core"},
    )

    client_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), index=True
    )
    agent_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_versions.id", ondelete="SET NULL")
    )
    agent_instance_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_instances.id", ondelete="SET NULL")
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    workflow_run_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    # How many of the most recent turns a run reads back. Visible on the record
    # so the cap is a stated fact rather than a number hidden in the runner.
    context_turn_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    turn_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    opened_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    opened_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
    closed_at: Mapped[object | None] = mapped_column(DateTime(timezone=True))
    # Retention (migration 0032): when the content went, and when the metadata goes.
    content_purged_at: Mapped[object | None] = mapped_column(DateTime(timezone=True))
    metadata_expires_at: Mapped[object | None] = mapped_column(DateTime(timezone=True))


class AgentSessionTurn(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "agent_session_turns"
    __table_args__ = (
        CheckConstraint("sequence >= 1", name="ck_agent_session_turn_sequence"),
        CheckConstraint("speaker IN ('agent', 'user', 'system', 'tool')", name="ck_agent_session_turn_speaker"),
        UniqueConstraint("session_id", "sequence", name="uq_agent_session_turn_sequence"),
        {"schema": "core"},
    )

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    speaker: Mapped[str] = mapped_column(String(20), nullable=False)
    # Exactly one of these two is set, which the check constraint in migration
    # 0033 enforces. With a content store configured the text lives there and this
    # row keeps only the reference, so a database backup never holds the content.
    content: Mapped[str | None] = mapped_column(Text)
    content_ref: Mapped[str | None] = mapped_column(Text)
    # What survives the content: the tool's name, how the call ended, and its
    # error code. Never the arguments and never the result.
    tool_name: Mapped[str | None] = mapped_column(String(100))
    outcome_summary: Mapped[str | None] = mapped_column(String(200))
    error_code: Mapped[str | None] = mapped_column(String(50))


class AgentSessionMetadata(Base):
    """What is left of a session after its content is deleted (migration 0032).

    Founder decision 2026-12-09: metadata may be kept for twelve months, and it
    must not contain conversation text, document content or a secret. This table
    has no column that could hold any of those, which is the point of it being
    separate from the session rather than a set of nullable fields on it.
    """

    __tablename__ = "agent_session_metadata"
    __table_args__ = (
        CheckConstraint("cost_amount IS NULL OR cost_amount >= 0", name="ck_session_metadata_cost"),
        CheckConstraint("total_tokens IS NULL OR total_tokens >= 0", name="ck_session_metadata_tokens"),
        {"schema": "core"},
    )

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_sessions.id", ondelete="CASCADE"), primary_key=True
    )
    client_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    agent_role_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    agent_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    agent_instance_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    model: Mapped[str | None] = mapped_column(String(100))
    task_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    workflow_run_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    execution_status: Mapped[str | None] = mapped_column(String(30))
    prompt_tokens: Mapped[int | None] = mapped_column(Integer)
    completion_tokens: Mapped[int | None] = mapped_column(Integer)
    total_tokens: Mapped[int | None] = mapped_column(Integer)
    cost_amount: Mapped[object | None] = mapped_column(Numeric(14, 6))
    cost_currency: Mapped[str | None] = mapped_column(CHAR(3))
    tool_calls: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    content_purged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
