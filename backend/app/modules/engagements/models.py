"""Engagements, contracts and service scopes (TIS-001 Part 4.3 C).

Tenant-safe relationships (TIS-001 Part 4.5): ``engagements`` and ``contracts``
carry a unique ``(client_id, id)`` key so child tables can hold a composite
foreign key on ``(client_id, parent_id)``. A cross-client parent is then
rejected by the database, not only by application code.
"""
from __future__ import annotations

import enum
import uuid
from datetime import date

from sqlalchemy import Date, ForeignKey, ForeignKeyConstraint, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TenantScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin, enum_column


class ReadinessCheckType(str, enum.Enum):
    """ACOS-001 Part 4.5: contract, onboarding, security, service readiness."""

    CONTRACT = "contract"
    ONBOARDING = "onboarding"
    SECURITY = "security"
    SERVICE_READINESS = "service_readiness"


class ReadinessStatus(str, enum.Enum):
    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"


class Contract(Base, UUIDPrimaryKeyMixin, TenantScopedMixin, TimestampMixin):
    __tablename__ = "contracts"
    __table_args__ = (UniqueConstraint("client_id", "id", name="uq_contract_client_id_id"), {"schema": "core"})

    client_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    contract_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    contract_status: Mapped[str | None] = mapped_column(String(32), nullable=True, default="draft")
    signed_date: Mapped[date | None] = mapped_column(Date)
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    contract_document_id: Mapped[str | None] = mapped_column(String(300))


class Engagement(Base, UUIDPrimaryKeyMixin, TenantScopedMixin, TimestampMixin):
    __tablename__ = "engagements"

    client_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    engagement_code: Mapped[str | None] = mapped_column(String(32), nullable=True, unique=True)
    # Composite tenant-safe FK: the contract must belong to the same client.
    contract_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    service_package_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.service_packages.id", ondelete="SET NULL")
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    sla_definition: Mapped[dict | None] = mapped_column(JSONB)
    service_limits: Mapped[dict | None] = mapped_column(JSONB)

    __table_args__ = (
        UniqueConstraint("client_id", "id", name="uq_engagement_client_id_id"),
        ForeignKeyConstraint(
            ["client_id", "contract_id"],
            ["core.contracts.client_id", "core.contracts.id"],
            name="fk_engagement_contract_same_client",
            ondelete="SET NULL",
        ), {"schema": "core"})


class ServiceScope(Base, UUIDPrimaryKeyMixin, TenantScopedMixin, TimestampMixin):
    __tablename__ = "service_scopes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["client_id", "engagement_id"],
            ["core.engagements.client_id", "core.engagements.id"],
            name="fk_service_scope_engagement_same_client",
            ondelete="CASCADE",
        ), {"schema": "core"})

    client_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    engagement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    service_code: Mapped[str | None] = mapped_column(String(64))
    # Limits come from the Master Blueprint service packages; null means unstated.
    transaction_limit: Mapped[int | None] = mapped_column(Integer)
    bank_account_limit: Mapped[int | None] = mapped_column(Integer)
    delivery_frequency: Mapped[str | None] = mapped_column(String(64))
    sla_configuration: Mapped[dict | None] = mapped_column(JSONB)
    scope_description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class ClientAccountingConfiguration(Base, UUIDPrimaryKeyMixin, TenantScopedMixin, TimestampMixin):
    __tablename__ = "client_accounting_configurations"
    __table_args__ = {"schema": "core"}

    client_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    accounting_system: Mapped[str | None] = mapped_column(String(120))
    external_entity_reference: Mapped[str | None] = mapped_column(String(200), index=True)
    base_currency: Mapped[str | None] = mapped_column(String(3))
    fiscal_year_start_month: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")


class ClientReadinessCheck(Base, UUIDPrimaryKeyMixin, TenantScopedMixin, TimestampMixin):
    __tablename__ = "client_readiness_checks"

    client_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    check_type: Mapped[ReadinessCheckType] = mapped_column(
        enum_column(ReadinessCheckType, "readiness_check_type"), nullable=False
    )
    status: Mapped[ReadinessStatus] = mapped_column(
        enum_column(ReadinessStatus, "readiness_status"), nullable=False, default=ReadinessStatus.PENDING
    )
    evidence_reference: Mapped[str | None] = mapped_column(String(300))
    notes: Mapped[str | None] = mapped_column(Text)
    completed_at: Mapped[date | None] = mapped_column(Date)
