from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.modules.clients.models import ClientStatus
from app.modules.engagements.models import ReadinessCheckType, ReadinessStatus
from app.shared.schemas import TimestampedOut


class ClientCreate(BaseModel):
    # Founder decision 2026-12-09: a client record must say whether it is
    # synthetic while real client data is not permitted.
    data_classification: str | None = Field(default=None, max_length=32)
    client_code: str = Field(min_length=2, max_length=32)
    legal_name: str = Field(min_length=1, max_length=300)
    organization_name: str | None = Field(default=None, max_length=200)
    country_code: str | None = Field(default=None, min_length=2, max_length=2)
    reporting_currency: str | None = Field(default=None, min_length=3, max_length=3)
    source_reference: str | None = Field(default=None, max_length=200)


class ClientUpdate(BaseModel):
    legal_name: str | None = Field(default=None, min_length=1, max_length=300)
    organization_name: str | None = Field(default=None, max_length=200)
    country_code: str | None = Field(default=None, min_length=2, max_length=2)
    reporting_currency: str | None = Field(default=None, min_length=3, max_length=3)


class ClientStatusChange(BaseModel):
    status: ClientStatus
    reason: str | None = Field(default=None, max_length=500)


class ClientOut(TimestampedOut):
    data_classification: str | None = None
    organization_id: uuid.UUID
    client_code: str
    legal_name: str
    organization_name: str | None
    status: ClientStatus
    country_code: str | None
    preferred_language: str | None
    reporting_currency: str | None
    timezone: str | None
    activated_at: date | None
    source_reference: str | None


class ClientEntityCreate(BaseModel):
    legal_name: str = Field(min_length=1, max_length=300)
    registration_number: str | None = Field(default=None, max_length=120)
    country_code: str | None = Field(default=None, min_length=2, max_length=2)
    functional_currency: str | None = Field(default=None, min_length=3, max_length=3)
    accounting_framework: str | None = Field(default=None, max_length=64)
    fiscal_year_end: date | None = None
    is_primary: bool = False


class ClientEntityOut(TimestampedOut):
    tenant_id: uuid.UUID
    client_id: uuid.UUID
    legal_name: str
    registration_number: str | None
    country_code: str | None
    functional_currency: str | None
    accounting_framework: str | None
    fiscal_year_end: date | None
    status: str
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
    name: str | None = Field(default=None, max_length=200)
    engagement_code: str | None = Field(default=None, max_length=32)
    contract_id: uuid.UUID | None = None
    service_package_id: uuid.UUID | None = None
    status: str = Field(default="draft", max_length=32)
    start_date: date | None = None
    end_date: date | None = None
    sla_definition: dict | None = None
    service_limits: dict | None = None


class EngagementOut(TimestampedOut):
    tenant_id: uuid.UUID
    client_id: uuid.UUID
    engagement_code: str | None
    contract_id: uuid.UUID | None
    service_package_id: uuid.UUID | None
    name: str | None
    status: str
    start_date: date | None
    end_date: date | None
    sla_definition: dict | None
    service_limits: dict | None


class ContractCreate(BaseModel):
    contract_number: str = Field(min_length=1, max_length=120)
    contract_status: str = Field(default="draft", max_length=32)
    signed_date: date | None = None
    start_date: date | None = None
    end_date: date | None = None
    contract_document_id: str | None = Field(default=None, max_length=300)


class ContractOut(TimestampedOut):
    tenant_id: uuid.UUID
    client_id: uuid.UUID
    contract_number: str
    contract_status: str
    signed_date: date | None
    start_date: date | None
    end_date: date | None
    contract_document_id: str | None


class ServiceScopeCreate(BaseModel):
    scope_description: str | None = None
    service_code: str | None = Field(default=None, max_length=64)
    engagement_id: uuid.UUID | None = None
    transaction_limit: int | None = Field(default=None, ge=0)
    bank_account_limit: int | None = Field(default=None, ge=0)
    delivery_frequency: str | None = Field(default=None, max_length=64)
    sla_configuration: dict | None = None
    status: str = Field(default="active", max_length=32)


class ServiceScopeOut(TimestampedOut):
    tenant_id: uuid.UUID
    client_id: uuid.UUID
    engagement_id: uuid.UUID | None
    service_code: str | None
    transaction_limit: int | None
    bank_account_limit: int | None
    delivery_frequency: str | None
    sla_configuration: dict | None
    scope_description: str | None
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
    fiscal_year_start_month: int | None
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
