"""Client registry (ACOS-001 ACOS-05, TIS-001 Part 4.3 C).

``clients.id`` *is* the tenant identifier. Every client-scoped table carries
``client_id`` (the TIS-001 column) plus ``tenant_id`` from ``TenantScopedMixin``,
which is the key the row level security policies read.
"""
from __future__ import annotations

import enum
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import Boolean, Date, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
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
    # Code-only addition (Founder decision 2026-12-09): while real client data is
    # not allowed, only a record marked "synthetic" may be created. NULL means
    # the classification is unknown, which is treated as not synthetic.
    data_classification: Mapped[str | None] = mapped_column(String(32))


class ServicePackage(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Commercial catalogue entry. Corporate data, not tenant scoped.

    The columns below ``description`` come from the Database Build Pack v1.0
    seed. ``starting_price`` stays empty: neither DBI-001 nor the pack states a
    package price, and prices belong to ``core.package_prices``.
    """

    __tablename__ = "service_packages"
    __table_args__ = {"schema": "core"}

    package_code: Mapped[str | None] = mapped_column(String(60), nullable=True, unique=True)
    package_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str | None] = mapped_column(Text)
    market: Mapped[str | None] = mapped_column(String(30))
    currency: Mapped[str | None] = mapped_column(String(3))
    included_transactions: Mapped[int | None] = mapped_column(Integer)
    included_bank_accounts: Mapped[int | None] = mapped_column(Integer)
    package_configuration: Mapped[dict | None] = mapped_column(JSONB)
    starting_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class ServiceCatalog(Base, UUIDPrimaryKeyMixin):
    """One service the agency sells (Database Build Pack v1.0)."""

    __tablename__ = "service_catalog"
    __table_args__ = {"schema": "core"}

    service_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    service_name: Mapped[str] = mapped_column(String(150), nullable=False)
    service_category: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")


class PackageService(Base, UUIDPrimaryKeyMixin):
    """Which catalogue services a package includes (Database Build Pack v1.0)."""

    __tablename__ = "package_services"
    __table_args__ = {"schema": "core"}

    package_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.service_packages.id"), nullable=False
    )
    service_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.service_catalog.id"), nullable=False
    )
    included: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    configuration: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class PackagePrice(Base, UUIDPrimaryKeyMixin):
    """A package price range (Database Build Pack v1.0). No rows are seeded."""

    __tablename__ = "package_prices"
    __table_args__ = {"schema": "core"}

    package_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("core.service_packages.id"), nullable=False
    )
    country_code: Mapped[str | None] = mapped_column(String(2))
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    minimum_monthly_fee: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    maximum_monthly_fee: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_until: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")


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
