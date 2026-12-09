"""Organization registry (ACOS-001 Module ACOS-01, Part 10.2)."""
from __future__ import annotations

import enum
import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin, enum_column


class RecordStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ARCHIVED = "archived"


class Organization(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    legal_name: Mapped[str | None] = mapped_column(String(300))
    status: Mapped[RecordStatus] = mapped_column(
        enum_column(RecordStatus, "organization_status"), nullable=False, default=RecordStatus.ACTIVE
    )
    source_reference: Mapped[str | None] = mapped_column(String(200))


class Department(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "departments"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    parent_department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL")
    )
    # Circular with agent_roles.department_id; created with use_alter.
    head_agent_role_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "agent_roles.id",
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

    ACOS-001 Part 4.1: "The system must distinguish logical positions from
    active execution instances."
    """

    __tablename__ = "positions"

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="CASCADE"), nullable=False, index=True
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
    LINE = "line"
    COORDINATION = "coordination"
    INDEPENDENT_ESCALATION = "independent_escalation"


class ReportingRelationship(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "reporting_relationships"

    subordinate_position_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("positions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    manager_position_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("positions.id", ondelete="SET NULL")
    )
    # Manager named in the source document but not a position (e.g. "Founder & CEO").
    manager_label: Mapped[str | None] = mapped_column(String(200))
    relationship_type: Mapped[RelationshipType] = mapped_column(
        enum_column(RelationshipType, "relationship_type"),
        nullable=False,
        default=RelationshipType.LINE,
    )
    source_reference: Mapped[str | None] = mapped_column(String(200))
