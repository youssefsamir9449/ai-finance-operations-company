"""Agent registry (ACOS-001 Module ACOS-02, TIS-001 Part 4.3 B)."""
from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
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
    __table_args__ = {"schema": "core"}

    agent_code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True, index=True)
    agent_name: Mapped[str] = mapped_column(String(200), nullable=False)
    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.departments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # ACOS-001 Part 4.1 requires the Position ID alongside the logical role.
    position_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("positions.id", ondelete="SET NULL"), index=True
    )
    job_title: Mapped[str] = mapped_column(String(200), nullable=False)
    role_version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0")
    role_status: Mapped[AgentStatus | None] = mapped_column(
        enum_column(AgentStatus, "agent_status"), nullable=True, default=AgentStatus.PROPOSED
    )

    @property
    def status(self) -> AgentStatus:
        """The API keeps calling it ``status``; the database column is ``role_status``."""
        return self.role_status

    # Reporting: code from the document plus a resolved self-reference when the
    # manager is itself a registered role.
    manager_agent_code: Mapped[str | None] = mapped_column(String(32))
    reports_to_label: Mapped[str | None] = mapped_column(String(200))
    manager_role_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="SET NULL"), index=True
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
    """Versioned Agent specification (TIS-001 Part 4.3 B).

    Production Agents must use immutable approved versions: a row becomes
    executable only when ``status`` is ``approved`` and ``approved_at``
    is set.
    """

    __tablename__ = "agent_versions"
    __table_args__ = (
        UniqueConstraint("agent_role_id", "version_number", name="uq_agent_version_number"), {"schema": "core"})

    agent_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    system_prompt: Mapped[str | None] = mapped_column(Text)
    input_schema: Mapped[dict | None] = mapped_column(JSONB)
    output_schema: Mapped[dict | None] = mapped_column(JSONB)
    configuration: Mapped[dict | None] = mapped_column(JSONB)
    status: Mapped[str | None] = mapped_column(String(30), nullable=True, default="draft")
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    agent_role: Mapped[AgentRole] = relationship(back_populates="versions")


class AgentPrompt(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Prompt history. ACOS-001 Part 3.2: agent instructions are version-controlled."""

    __tablename__ = "agent_prompts"

    agent_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_label: Mapped[str] = mapped_column(String(32), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)


class AgentToolProfile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "agent_tool_profiles"

    agent_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    tools: Mapped[list | None] = mapped_column(JSONB)


class AgentInstance(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An operational instance of a role, optionally bound to one client tenant.

    TIS-001 Part 4.3 B: client-specific instances must have explicitly assigned
    client scopes.
    """

    __tablename__ = "agent_instances"
    __table_args__ = (
        # DBI-001 16.4: one name per role and tenant, so an instance cannot be
        # duplicated. NULLS NOT DISTINCT covers the corporate instance (no
        # client) under the same rule.
        Index(
            "uq_agent_instance_name",
            "agent_role_id",
            "client_id",
            "instance_name",
            unique=True,
            postgresql_nulls_not_distinct=True,
        ),
        {"schema": "core"},
    )

    agent_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_versions.id", ondelete="SET NULL")
    )
    # TIS-001 Part 4.3 B names this column client_id; it is the tenant key.
    client_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), index=True
    )
    instance_name: Mapped[str] = mapped_column(String(200), nullable=False)
    runtime_profile: Mapped[dict | None] = mapped_column(JSONB)
    status: Mapped[AgentStatus] = mapped_column(
        enum_column(AgentStatus, "agent_instance_status"), nullable=False, default=AgentStatus.PROPOSED
    )

    @property
    def name(self) -> str:
        """The API calls the column ``name``; the database column is ``instance_name``."""
        return self.instance_name

    @property
    def tenant_id(self):
        """The API calls the tenant key ``tenant_id``; DBI-001 names it ``client_id``."""
        return self.client_id


class AgentPermission(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Permission profile: what one role may do, where, and with what approval."""

    __tablename__ = "agent_permissions"

    agent_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    permission_code: Mapped[str] = mapped_column(String(120), nullable=False)
    client_scope: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE")
    )
    engagement_scope: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    data_classification: Mapped[str | None] = mapped_column(String(64))
    requires_approval: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    approval_type: Mapped[ApprovalType | None] = mapped_column(
        enum_column(ApprovalType, "agent_permission_approval_type")
    )
    granted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("identity.users.id", ondelete="SET NULL")
    )
    approval_request_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
