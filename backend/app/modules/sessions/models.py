"""Agent conversation sessions (TIS-001 Part 11.5).

A session holds multi-turn context only. Tasks, workflow status, approvals,
transactions and audit evidence stay in their own stores, which is why none of
those live here as a status or an amount.
"""
from __future__ import annotations

import uuid

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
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
    content: Mapped[str] = mapped_column(Text, nullable=False)
