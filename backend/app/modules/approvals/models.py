"""Approval engine (ACOS-001 Module ACOS-08, Part 8.3/8.4, Part 10.2)."""
from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.permissions import ApprovalType, AuthorityLevel
from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin, enum_column


class ApprovalStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class ExecutionStatus(str, enum.Enum):
    NOT_STARTED = "not_started"
    EXECUTED = "executed"
    FAILED = "failed"


class ApprovalPolicy(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """One row per line of the Master Blueprint Part 11.2 approval matrix."""

    __tablename__ = "approval_policies"
    __table_args__ = {"schema": "security"}

    activity: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    preparing_agent: Mapped[str] = mapped_column(String(200), nullable=False)
    reviewing_agent: Mapped[str] = mapped_column(String(200), nullable=False)
    approval_authority: Mapped[str] = mapped_column(String(200), nullable=False)
    # Only set where the matrix wording names one of the three approval types.
    approval_type: Mapped[ApprovalType | None] = mapped_column(
        enum_column(ApprovalType, "approval_policy_type")
    )
    authority_level: Mapped[AuthorityLevel | None] = mapped_column(
        enum_column(AuthorityLevel, "approval_policy_level")
    )
    source_reference: Mapped[str | None] = mapped_column(String(200))


class ApprovalRequest(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "approval_requests"
    __table_args__ = {"schema": "ops"}

    tenant_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), index=True
    )
    activity: Mapped[str] = mapped_column(String(200), nullable=False)
    policy_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("security.approval_policies.id", ondelete="SET NULL")
    )
    approval_type: Mapped[ApprovalType] = mapped_column(
        enum_column(ApprovalType, "approval_request_type"), nullable=False
    )
    requested_action: Mapped[str] = mapped_column(String(200), nullable=False)
    target_type: Mapped[str] = mapped_column(String(120), nullable=False)
    target_id: Mapped[str] = mapped_column(String(120), nullable=False)
    amount: Mapped[float | None] = mapped_column(Numeric(20, 4))
    currency: Mapped[str | None] = mapped_column(String(3))
    beneficiary: Mapped[str | None] = mapped_column(String(300))
    risk_level: Mapped[str | None] = mapped_column(String(64))
    requested_action: Mapped[str | None] = mapped_column(Text)
    evidence: Mapped[dict | None] = mapped_column(JSONB)
    status: Mapped[ApprovalStatus] = mapped_column(
        enum_column(ApprovalStatus, "approval_status"), nullable=False, default=ApprovalStatus.PENDING
    )
    approver_type: Mapped[str | None] = mapped_column(String(200))
    requested_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("identity.users.id", ondelete="SET NULL")
    )
    requesting_agent_role_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="SET NULL")
    )
    # TIS-001 Part 7.3: the approval is bound to the exact action. ``payload_hash``
    # is the sha256 of the canonical material fields; if they change the approval
    # no longer authorizes execution.
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    execution_status: Mapped[ExecutionStatus] = mapped_column(
        enum_column(ExecutionStatus, "approval_execution_status"),
        nullable=False,
        default=ExecutionStatus.NOT_STARTED,
    )
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DecisionKind(str, enum.Enum):
    APPROVED = "approved"
    REJECTED = "rejected"


class ApprovalDecision(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "approval_decisions"
    __table_args__ = {"schema": "ops"}

    # Decisions are tenant scoped through their request; the column is carried
    # so row level security can be enforced on the table itself.
    tenant_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), index=True
    )
    approval_request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ops.approval_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    decision: Mapped[DecisionKind] = mapped_column(
        enum_column(DecisionKind, "approval_decision_kind"), nullable=False
    )
    approver_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("identity.users.id", ondelete="SET NULL")
    )
    decided_by_label: Mapped[str | None] = mapped_column(String(200))
    decision_reason: Mapped[str | None] = mapped_column(Text)
    evidence_reference: Mapped[str | None] = mapped_column(String(300))
    authenticated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
