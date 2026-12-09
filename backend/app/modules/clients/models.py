"""Client registry (ACOS-001 ACOS-05, TIS-001 Part 4.3 C).

``clients.id`` *is* the tenant identifier. Every client-scoped table carries
``client_id`` (the TIS-001 column) plus ``tenant_id`` from ``TenantScopedMixin``,
which is the key the row level security policies read.
"""
from __future__ import annotations

import enum
import uuid
from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TenantScopedMixin, TimestampMixin, UUIDPrimaryKeyMixin, enum_column


class ClientStatus(str, enum.Enum):
    """ACOS-001 Part 4.5 client lifecycle."""

    PROSPECT = "prospect"
    QUALIFIED = "qualified"
    PROPOSAL = "proposal"
    CONTRACT_PENDING = "contract_pending"
    ONBOARDING = "onboarding"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    OFFBOARDING = "offboarding"
    ARCHIVED = "archived"


class Client(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "clients"
    __table_args__ = {"schema": "core"}

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.organizations.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    client_code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    legal_name: Mapped[str] = mapped_column(String(300), nullable=False)
    # TIS-001 Part 4.3 C names the trading name ``organization_name``.
    organization_name: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[ClientStatus] = mapped_column(
        enum_column(ClientStatus, "client_status"), nullable=False, default=ClientStatus.PROSPECT
    )
    country_code: Mapped[str | None] = mapped_column(String(2))
    preferred_language: Mapped[str | None] = mapped_column(String(32))
    reporting_currency: Mapped[str | None] = mapped_column(String(3))
    timezone: Mapped[str | None] = mapped_column(String(64))
    activated_at: Mapped[date | None] = mapped_column(Date)
    source_reference: Mapped[str | None] = mapped_column(String(200))


class ServicePackage(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Commercial catalogue entry. Corporate data, not tenant scoped."""

    __tablename__ = "service_packages"
    __table_args__ = {"schema": "core"}

    package_code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    package_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class ClientEntity(Base, UUIDPrimaryKeyMixin, TenantScopedMixin, TimestampMixin):
    __tablename__ = "client_entities"
    __table_args__ = {"schema": "core"}

    client_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    legal_name: Mapped[str] = mapped_column(String(300), nullable=False)
    registration_number: Mapped[str | None] = mapped_column(String(120))
    country_code: Mapped[str | None] = mapped_column(String(2))
    functional_currency: Mapped[str | None] = mapped_column(String(3))
    accounting_framework: Mapped[str | None] = mapped_column(String(64))
    fiscal_year_end: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class ClientContact(Base, UUIDPrimaryKeyMixin, TenantScopedMixin, TimestampMixin):
    __tablename__ = "client_contacts"

    client_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str | None] = mapped_column(String(320))
    phone: Mapped[str | None] = mapped_column(String(40))
    role_title: Mapped[str | None] = mapped_column(String(200))
    is_authorized_signatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
