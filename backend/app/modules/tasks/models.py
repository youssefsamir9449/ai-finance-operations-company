"""Task records (TIS-001 Part 4.3 D).

A task is the durable unit of work. Every state transition is appended to
``task_events``, so the history is never reconstructed from the current row.
"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, OptionalTenantMixin, TimestampMixin, UUIDPrimaryKeyMixin, enum_column


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    READY = "ready"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    WAITING_HANDOFF = "waiting_handoff"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    INTERRUPTED = "interrupted"

    @property
    def terminal(self) -> bool:
        return self in {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED}


class Priority(str, enum.Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class DependencyType(str, enum.Enum):
    FINISH_TO_START = "finish_to_start"


class Task(Base, UUIDPrimaryKeyMixin, OptionalTenantMixin, TimestampMixin):
    __tablename__ = "tasks"
    __table_args__ = (UniqueConstraint("client_id", "id", name="uq_task_client_id_id"), {"schema": "ops"})

    client_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), index=True
    )
    engagement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    workflow_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ops.workflow_runs.id", ondelete="SET NULL"), index=True
    )
    task_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    task_type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    assigned_agent_instance_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_instances.id", ondelete="SET NULL")
    )
    supervising_agent_role_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="SET NULL"), index=True
    )
    priority: Mapped[Priority] = mapped_column(
        enum_column(Priority, "task_priority"), nullable=False, default=Priority.P3
    )
    status: Mapped[TaskStatus] = mapped_column(
        enum_column(TaskStatus, "task_status"), nullable=False, default=TaskStatus.PENDING
    )
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # DBI-001 ops.tasks: the scope the task belongs to, and when work started.
    scope_type: Mapped[str | None] = mapped_column(String(20))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    idempotency_key: Mapped[str | None] = mapped_column(String(200), index=True)
    # Optimistic locking (TIS-001 Part 12.5).
    record_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failure_category: Mapped[str | None] = mapped_column(String(48))
    failure_reason: Mapped[str | None] = mapped_column(Text)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TaskEvent(Base, UUIDPrimaryKeyMixin, OptionalTenantMixin, TimestampMixin):
    __tablename__ = "task_events"
    __table_args__ = {"schema": "ops"}

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ops.tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32))
    new_status: Mapped[str | None] = mapped_column(String(32))
    actor_type: Mapped[str] = mapped_column(String(32), nullable=False, default="system")
    actor_id: Mapped[str | None] = mapped_column(String(64))
    event_data: Mapped[dict | None] = mapped_column(JSONB)
    client_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))


class TaskDependency(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "task_dependencies"
    __table_args__ = (
        # TIS-001 Part 4.3 D: the database must reject invalid self-dependencies.
        CheckConstraint("task_id <> depends_on_task_id", name="ck_task_dependency_not_self"),
        UniqueConstraint("task_id", "depends_on_task_id", name="uq_task_dependency"), {"schema": "ops"})

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ops.tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    depends_on_task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ops.tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dependency_type: Mapped[DependencyType] = mapped_column(
        enum_column(DependencyType, "task_dependency_type"),
        nullable=False,
        default=DependencyType.FINISH_TO_START,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")


class TaskHandoff(Base, UUIDPrimaryKeyMixin, OptionalTenantMixin, TimestampMixin):
    """A recorded handover of a task between two Agent roles.

    TIS-001 Part 12.1 requires explicit state transitions; a handoff is one, so
    it gets its own record instead of being inferred from two task events.
    """

    __tablename__ = "task_handoffs"
    __table_args__ = {"schema": "ops"}

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ops.tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_agent_role_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="SET NULL")
    )
    to_agent_role_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="SET NULL"), index=True
    )
    reason: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
