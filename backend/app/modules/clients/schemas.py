from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.modules.clients.models import ClientStatus, ReadinessCheckType, ReadinessStatus
from app.shared.schemas import TimestampedOut


class ClientCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    legal_name: str = Field(min_length=1, max_length=300)
    display_name: str | None = Field(default=None, max_length=200)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    base_currency: str | None = Field(default=None, min_length=3, max_length=3)
    source_reference: str | None = Field(default=None, max_length=200)


class ClientUpdate(BaseModel):
    legal_name: str | None = Field(default=None, min_length=1, max_length=300)
    display_name: str | None = Field(default=None, max_length=200)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    base_currency: str | None = Field(default=None, min_length=3, max_length=3)


class ClientStatusChange(BaseModel):
    status: ClientStatus
    reason: str | None = Field(default=None, max_length=500)


class ClientOut(TimestampedOut):
    organization_id: uuid.UUID
    code: str
    legal_name: str
    display_name: str | None
    status: ClientStatus
    country: str | None
    base_currency: str | None
    activated_at: date | None
    source_reference: str | None


class ClientEntityCreate(BaseModel):
    legal_name: str = Field(min_length=1, max_length=300)
    registration_number: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    functional_currency: str | None = Field(default=None, min_length=3, max_length=3)
    is_primary: bool = False


class ClientEntityOut(TimestampedOut):
    tenant_id: uuid.UUID
    client_id: uuid.UUID
    legal_name: str
    registration_number: str | None
    country: str | None
    functional_currency: str | None
    is_primary: bool


class ClientContactCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=40)
    role_title: str | None = Field(default=None, max_length=200)
    is_authorized_signatory: bool = False
    is_primary: bool = False


class ClientContactOut(TimestampedOut):
    tenant_id: uuid.UUID
    client_id: uuid.UUID
    full_name: str
    email: str | None
    phone: str | None
    role_title: str | None
    is_authorized_signatory: bool
    is_primary: bool


class EngagementCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    service_package_id: uuid.UUID | None = None
    status: str = Field(default="draft", max_length=32)
    starts_on: date | None = None
    ends_on: date | None = None
    sla_definition: dict | None = None
    service_limits: dict | None = None


class EngagementOut(TimestampedOut):
    tenant_id: uuid.UUID
    client_id: uuid.UUID
    service_package_id: uuid.UUID | None
    name: str
    status: str
    starts_on: date | None
    ends_on: date | None
    sla_definition: dict | None
    service_limits: dict | None


class ContractCreate(BaseModel):
    reference: str = Field(min_length=1, max_length=120)
    status: str = Field(default="draft", max_length=32)
    signed_on: date | None = None
    effective_from: date | None = None
    effective_to: date | None = None
    document_reference: str | None = Field(default=None, max_length=300)


class ContractOut(TimestampedOut):
    tenant_id: uuid.UUID
    client_id: uuid.UUID
    reference: str
    status: str
    signed_on: date | None
    effective_from: date | None
    effective_to: date | None
    document_reference: str | None


class ServiceScopeCreate(BaseModel):
    scope_description: str = Field(min_length=1)
    engagement_id: uuid.UUID | None = None
    status: str = Field(default="active", max_length=32)


class ServiceScopeOut(TimestampedOut):
    tenant_id: uuid.UUID
    client_id: uuid.UUID
    engagement_id: uuid.UUID | None
    scope_description: str
    status: str


class AccountingConfigurationCreate(BaseModel):
    accounting_system: str | None = Field(default=None, max_length=120)
    external_entity_reference: str | None = Field(default=None, max_length=200)
    base_currency: str | None = Field(default=None, min_length=3, max_length=3)
    fiscal_year_start_month: int | None = Field(default=None, ge=1, le=12)
    status: str = Field(default="draft", max_length=32)


class AccountingConfigurationOut(TimestampedOut):
    tenant_id: uuid.UUID
    client_id: uuid.UUID
    accounting_system: str | None
    external_entity_reference: str | None
    base_currency: str | None
    fiscal_year_start_month: Decimal | None
    status: str


class ReadinessCheckCreate(BaseModel):
    check_type: ReadinessCheckType
    status: ReadinessStatus = ReadinessStatus.PENDING
    evidence_reference: str | None = Field(default=None, max_length=300)
    notes: str | None = None


class ReadinessCheckOut(TimestampedOut):
    tenant_id: uuid.UUID
    client_id: uuid.UUID
    check_type: ReadinessCheckType
    status: ReadinessStatus
    evidence_reference: str | None
    notes: str | None
    completed_at: date | None
