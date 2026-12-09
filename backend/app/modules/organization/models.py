"""Organization registry (ACOS-001 Module ACOS-01, TIS-001 Part 4.3 A)."""
from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin, enum_column


class RecordStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ARCHIVED = "archived"


class Organization(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "organizations"
    __table_args__ = {"schema": "core"}

    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    legal_name: Mapped[str | None] = mapped_column(String(300))
    # TIS-001 Part 4.3 A. Null means the source documents do not state a value.
    base_currency: Mapped[str | None] = mapped_column(String(3))
    timezone: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[RecordStatus] = mapped_column(
        enum_column(RecordStatus, "organization_status"), nullable=False, default=RecordStatus.ACTIVE
    )
    source_reference: Mapped[str | None] = mapped_column(String(200))


class Department(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "departments"
    __table_args__ = {"schema": "core"}

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    department_code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    department_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    parent_department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.departments.id", ondelete="SET NULL")
    )
    # Database Blueprint seed order: departments are inserted without a head,
    # the 81 agent roles follow, and the head is then bound by agent_code.
    head_agent_code: Mapped[str | None] = mapped_column(
        String(16),
        ForeignKey(
            "core.agent_roles.agent_code",
            ondelete="SET NULL",
            use_alter=True,
            name="fk_department_head_agent",
        ),
    )
    # Circular with agent_roles.department_id; created with use_alter.
    head_agent_role_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "core.agent_roles.id",
            ondelete="SET NULL",
            use_alter=True,
            name="fk_departments_head_agent_role",
        ),
    )
    status: Mapped[RecordStatus] = mapped_column(
        enum_column(RecordStatus, "department_status"), nullable=False, default=RecordStatus.ACTIVE
    )
    source_reference: Mapped[str | None] = mapped_column(String(200))

    positions: Mapped[list["Position"]] = relationship(back_populates="department")


class Position(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A logical position. Execution instances live in ``agent_instances``.

    ACOS-001 Part 4.1 requires a Position ID in the agent registry; TIS-001
    Part 4.3 A does not list a positions table, so it is kept as an ACOS-001
    addition and ``agent_roles.position_id`` points at it.
    """

    __tablename__ = "positions"

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.departments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    is_department_head: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[RecordStatus] = mapped_column(
        enum_column(RecordStatus, "position_status"), nullable=False, default=RecordStatus.ACTIVE
    )
    source_reference: Mapped[str | None] = mapped_column(String(200))

    department: Mapped[Department] = relationship(back_populates="positions")


class RelationshipType(str, enum.Enum):
    """TIS-001 Part 4.3 A: "Direct or functional"."""

    DIRECT = "direct"
    FUNCTIONAL = "functional"


class ReportingRelationship(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Versioned reporting line between two registered Agent roles.

    TIS-001 Part 4.3 A: relationships must be versioned and must not create
    circular chains (the cycle check lives in ``app.modules.organization.service``).
    """

    __tablename__ = "reporting_relationships"

    subordinate_role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    manager_role_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.agent_roles.id", ondelete="SET NULL"), index=True
    )
    # Manager named in the source document but not a registered role
    # (e.g. "Founder & CEO").
    manager_label: Mapped[str | None] = mapped_column(String(200))
    relationship_type: Mapped[RelationshipType] = mapped_column(
        enum_column(RelationshipType, "relationship_type"),
        nullable=False,
        default=RelationshipType.DIRECT,
    )
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_reference: Mapped[str | None] = mapped_column(String(200))
