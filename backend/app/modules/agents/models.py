"""Agent registry (ACOS-001 Module ACOS-02, Part 10.2)."""
from __future__ import annotations

import enum
import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin, enum_column
from app.core.permissions import ApprovalType


class AgentStatus(str, enum.Enum):
    """ACOS-001 Part 4.2 required Agent statuses."""

    PROPOSED = "proposed"
    DEVELOPMENT = "development"
    TESTING = "testing"
    PILOT = "pilot"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    RETIRED = "retired"


class AgentRole(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """The logical role: one row per position in the workforce specification."""

    __tablename__ = "agent_roles"

    code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    job_title: Mapped[str] = mapped_column(String(200), nullable=False)
    role_version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0")
    status: Mapped[AgentStatus] = mapped_column(
        enum_column(AgentStatus, "agent_status"), nullable=False, default=AgentStatus.PROPOSED
    )

    # Reporting: code from the document plus a resolved self-reference when the
    # manager is itself a registered role.
    reports_to_code: Mapped[str | None] = mapped_column(String(32))
    reports_to_label: Mapped[str | None] = mapped_column(String(200))
    reports_to_role_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_roles.id", ondelete="SET NULL")
    )
    coordinates_with: Mapped[str | None] = mapped_column(String(200))
    direct_reports: Mapped[str | None] = mapped_column(Text)

    # Job specification fields. Null means the source document does not state it.
    mission: Mapped[str | None] = mapped_column(Text)
    responsibilities: Mapped[list | None] = mapped_column(JSONB)
    inputs: Mapped[list | None] = mapped_column(JSONB)
    outputs: Mapped[list | None] = mapped_column(JSONB)
    tools: Mapped[list | None] = mapped_column(JSONB)
    authority: Mapped[str | None] = mapped_column(Text)
    prohibitions: Mapped[str | None] = mapped_column(Text)
    restrictions: Mapped[str | None] = mapped_column(Text)
    escalation: Mapped[str | None] = mapped_column(Text)
    kpis: Mapped[list | None] = mapped_column(JSONB)
    priority: Mapped[str | None] = mapped_column(String(64))
    functional_independence: Mapped[str | None] = mapped_column(Text)
    independent_oversight: Mapped[str | None] = mapped_column(Text)

    source_document: Mapped[str | None] = mapped_column(String(200))
    source_section: Mapped[str | None] = mapped_column(String(200))

    versions: Mapped[list["AgentVersion"]] = relationship(back_populates="agent_role")


class AgentVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Configuration version. Every execution must name the version used."""

    __tablename__ = "agent_versions"

    agent_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_label: Mapped[str] = mapped_column(String(32), nullable=False)
    model_profile: Mapped[str | None] = mapped_column(String(200))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text)

    agent_role: Mapped[AgentRole] = relationship(back_populates="versions")


class AgentPrompt(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "agent_prompts"

    agent_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_label: Mapped[str] = mapped_column(String(32), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)


class AgentToolProfile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "agent_tool_profiles"

    agent_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    tools: Mapped[list | None] = mapped_column(JSONB)


class AgentInstance(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An operational instance of a role, optionally bound to one client tenant."""

    __tablename__ = "agent_instances"

    agent_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_versions.id", ondelete="SET NULL")
    )
    tenant_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[AgentStatus] = mapped_column(
        enum_column(AgentStatus, "agent_instance_status"), nullable=False, default=AgentStatus.PROPOSED
    )


class AgentPermission(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Permission profile: what one role may do, where, and with what approval."""

    __tablename__ = "agent_permissions"

    agent_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    permission_code: Mapped[str] = mapped_column(String(120), nullable=False)
    client_scope: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("clients.id", ondelete="CASCADE")
    )
    engagement_scope: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    data_classification: Mapped[str | None] = mapped_column(String(64))
    requires_approval: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    approval_type: Mapped[ApprovalType | None] = mapped_column(
        enum_column(ApprovalType, "agent_permission_approval_type")
    )
    granted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    approval_request_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
