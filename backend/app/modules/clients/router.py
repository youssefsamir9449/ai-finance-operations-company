"""Client registry APIs (ACOS-001 Module ACOS-05, Part 11.1).

Client records live inside a tenant. A founder works with corporate scope and
can see every client; a client user is pinned to their own tenant. Row level
security enforces the same boundary in the database (Part 7.3).
"""
from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import ensure_tenant_access, effective_tenant_filter, require
from app.core.config import settings
from app.core.exceptions import Conflict, NotFound, RuleViolation, ValidationFailure
from app.modules.identity.provider import Principal
from app.core.database import get_db
from app.modules.engagements.models import (
    ClientAccountingConfiguration,
    ClientReadinessCheck,
    Contract,
    Engagement,
    ReadinessCheckType,
    ReadinessStatus,
    ServiceScope,
)
from app.modules.clients.models import Client, ClientContact, ClientEntity, ClientStatus
from app.modules.organization.models import Organization
from app.modules.clients.schemas import (
    AccountingConfigurationCreate,
    AccountingConfigurationOut,
    ClientContactCreate,
    ClientContactOut,
    ClientCreate,
    ClientEntityCreate,
    ClientEntityOut,
    ClientOut,
    ClientStatusChange,
    ClientUpdate,
    ContractCreate,
    ContractOut,
    EngagementCreate,
    EngagementOut,
    ReadinessCheckCreate,
    ReadinessCheckOut,
    ServiceScopeCreate,
    ServiceScopeOut,
)
from app.modules.audit import service as audit

SYNTHETIC = "synthetic"

router = APIRouter(tags=["client"])

# ACOS-001 Part 4.5 lifecycle order.
LIFECYCLE: list[ClientStatus] = [
    ClientStatus.PROSPECT,
    ClientStatus.QUALIFIED,
    ClientStatus.PROPOSAL,
    ClientStatus.CONTRACT_PENDING,
    ClientStatus.ONBOARDING,
    ClientStatus.ACTIVE,
    ClientStatus.SUSPENDED,
    ClientStatus.OFFBOARDING,
    ClientStatus.ARCHIVED,
]

REQUIRED_FOR_ACTIVE = {
    ReadinessCheckType.CONTRACT,
    ReadinessCheckType.ONBOARDING,
    ReadinessCheckType.SECURITY,
    ReadinessCheckType.SERVICE_READINESS,
}


def _get_client(db: Session, client_id: uuid.UUID, principal: Principal) -> Client:
    client = db.get(Client, client_id)
    if client is None:
        raise NotFound("client not found")
    ensure_tenant_access(principal, client.id)
    return client


@router.get("/clients", response_model=list[ClientOut])
def list_clients(
    status: ClientStatus | None = Query(default=None),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> list[Client]:
    statement = select(Client).order_by(Client.client_code)
    tenant = effective_tenant_filter(principal)
    if tenant is not None:
        statement = statement.where(Client.id == tenant)
    if status is not None:
        statement = statement.where(Client.status == status)
    return list(db.execute(statement).scalars())


@router.post("/clients", response_model=ClientOut, status_code=201)
def create_client(
    payload: ClientCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:controlled_write")),
) -> Client:
    # Founder decision 2026-12-09: until the Egyptian data-protection review
    # clears real client data, only a synthetic client record may be created.
    if not settings.allow_real_client_data and payload.data_classification != SYNTHETIC:
        raise RuleViolation(
            "real client data is not allowed yet: a client record must be marked "
            "data_classification=synthetic while ALLOW_REAL_CLIENT_DATA is off",
            details={"data_classification": payload.data_classification},
        )
    organization = db.execute(select(Organization).limit(1)).scalar_one_or_none()
    if organization is None:
        raise NotFound("no organization exists yet")
    if db.execute(select(Client).where(Client.client_code == payload.client_code)).scalar_one_or_none():
        raise Conflict("client code already exists")
    client = Client(organization_id=organization.id, **payload.model_dump())
    db.add(client)
    db.flush()
    for check_type in REQUIRED_FOR_ACTIVE:
        db.add(
            ClientReadinessCheck(
                tenant_id=client.id, client_id=client.id, check_type=check_type,
                status=ReadinessStatus.PENDING,
            )
        )
    db.flush()
    audit.record(
        db,
        event_type="client.created",
        entity_type="client",
        entity_id=client.id,
        tenant_id=client.id,
        actor_user_id=principal.user_id,
        summary=f"client {client.client_code} created",
    )
    return client


@router.get("/clients/{client_id}", response_model=ClientOut)
def get_client(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> Client:
    return _get_client(db, client_id, principal)


@router.patch("/clients/{client_id}", response_model=ClientOut)
def update_client(
    client_id: uuid.UUID,
    payload: ClientUpdate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:controlled_write")),
) -> Client:
    client = _get_client(db, client_id, principal)
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(client, field, value)
    db.flush()
    audit.record(
        db,
        event_type="client.updated",
        entity_type="client",
        entity_id=client.id,
        tenant_id=client.id,
        actor_user_id=principal.user_id,
        summary=f"client {client.client_code} updated",
        payload={"changed": sorted(changes)},
    )
    return client


@router.post("/clients/{client_id}/status", response_model=ClientOut)
def change_client_status(
    client_id: uuid.UUID,
    payload: ClientStatusChange,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:controlled_write")),
) -> Client:
    client = _get_client(db, client_id, principal)
    if payload.status is client.status:
        raise Conflict(f"client is already {payload.status.value}")
    current_index = LIFECYCLE.index(client.status)
    target_index = LIFECYCLE.index(payload.status)
    if target_index != current_index + 1:
        raise RuleViolation(
            "client status must advance one lifecycle step at a time",
            details={"current": client.status.value, "requested": payload.status.value},
        )
    if payload.status is ClientStatus.ACTIVE:
        checks = {
            check.check_type: check
            for check in db.execute(
                select(ClientReadinessCheck).where(ClientReadinessCheck.client_id == client.id)
            ).scalars()
        }
        missing = [
            check_type.value
            for check_type in REQUIRED_FOR_ACTIVE
            if checks.get(check_type) is None or checks[check_type].status is not ReadinessStatus.PASSED
        ]
        if missing:
            raise RuleViolation(
                "client cannot become active before contract, onboarding, security and "
                "service readiness checks have passed",
                details={"unmet_checks": sorted(missing)},
            )
    previous = client.status
    client.status = payload.status
    if payload.status is ClientStatus.ACTIVE:
        client.activated_at = date.today()
    db.flush()
    audit.record(
        db,
        event_type="client.status_changed",
        entity_type="client",
        entity_id=client.id,
        tenant_id=client.id,
        actor_user_id=principal.user_id,
        summary=f"client {client.client_code}: {previous.value} -> {payload.status.value}",
        payload={"from": previous.value, "to": payload.status.value, "reason": payload.reason},
    )
    return client


@router.get("/clients/{client_id}/readiness", response_model=list[ReadinessCheckOut])
def list_readiness(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> list[ClientReadinessCheck]:
    _get_client(db, client_id, principal)
    return list(
        db.execute(
            select(ClientReadinessCheck)
            .where(ClientReadinessCheck.client_id == client_id)
            .order_by(ClientReadinessCheck.check_type)
        ).scalars()
    )


@router.post("/clients/{client_id}/readiness", response_model=ReadinessCheckOut)
def upsert_readiness(
    client_id: uuid.UUID,
    payload: ReadinessCheckCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:controlled_write")),
) -> ClientReadinessCheck:
    _get_client(db, client_id, principal)
    check = db.execute(
        select(ClientReadinessCheck).where(
            ClientReadinessCheck.client_id == client_id,
            ClientReadinessCheck.check_type == payload.check_type,
        )
    ).scalar_one_or_none()
    if check is None:
        check = ClientReadinessCheck(
            tenant_id=client_id, client_id=client_id, check_type=payload.check_type
        )
        db.add(check)
    check.status = payload.status
    check.evidence_reference = payload.evidence_reference
    check.notes = payload.notes
    check.completed_at = date.today() if payload.status is not ReadinessStatus.PENDING else None
    db.flush()
    audit.record(
        db,
        event_type="client.readiness_recorded",
        entity_type="client_readiness_check",
        entity_id=check.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary=f"{payload.check_type.value} check -> {payload.status.value}",
    )
    return check


# --- tenant-scoped child records -------------------------------------------


@router.get("/clients/{client_id}/entities", response_model=list[ClientEntityOut])
def list_entities(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> list[ClientEntity]:
    _get_client(db, client_id, principal)
    return list(
        db.execute(
            select(ClientEntity).where(ClientEntity.client_id == client_id).order_by(ClientEntity.legal_name)
        ).scalars()
    )


@router.post("/clients/{client_id}/entities", response_model=ClientEntityOut, status_code=201)
def create_entity(
    client_id: uuid.UUID,
    payload: ClientEntityCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:controlled_write")),
) -> ClientEntity:
    _get_client(db, client_id, principal)
    entity = ClientEntity(tenant_id=client_id, client_id=client_id, **payload.model_dump())
    db.add(entity)
    db.flush()
    audit.record(
        db,
        event_type="client_entity.created",
        entity_type="client_entity",
        entity_id=entity.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary=f"legal entity {entity.legal_name} created",
    )
    return entity


@router.get("/clients/{client_id}/contacts", response_model=list[ClientContactOut])
def list_contacts(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> list[ClientContact]:
    _get_client(db, client_id, principal)
    return list(
        db.execute(
            select(ClientContact).where(ClientContact.client_id == client_id).order_by(ClientContact.full_name)
        ).scalars()
    )


@router.post("/clients/{client_id}/contacts", response_model=ClientContactOut, status_code=201)
def create_contact(
    client_id: uuid.UUID,
    payload: ClientContactCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:controlled_write")),
) -> ClientContact:
    _get_client(db, client_id, principal)
    contact = ClientContact(tenant_id=client_id, client_id=client_id, **payload.model_dump())
    db.add(contact)
    db.flush()
    audit.record(
        db,
        event_type="client_contact.created",
        entity_type="client_contact",
        entity_id=contact.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary=f"client contact {contact.full_name} created",
    )
    return contact


@router.get("/clients/{client_id}/engagements", response_model=list[EngagementOut])
def list_engagements(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> list[Engagement]:
    _get_client(db, client_id, principal)
    return list(
        db.execute(
            select(Engagement).where(Engagement.client_id == client_id).order_by(Engagement.created_at)
        ).scalars()
    )


@router.post("/clients/{client_id}/engagements", response_model=EngagementOut, status_code=201)
def create_engagement(
    client_id: uuid.UUID,
    payload: EngagementCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:controlled_write")),
) -> Engagement:
    _get_client(db, client_id, principal)
    if payload.contract_id is not None:
        contract = db.get(Contract, payload.contract_id)
        if contract is None or contract.client_id != client_id:
            raise ValidationFailure(
                "the contract does not belong to this client",
                details={"contract_id": str(payload.contract_id)},
            )
    engagement = Engagement(tenant_id=client_id, client_id=client_id, **payload.model_dump())
    db.add(engagement)
    db.flush()
    audit.record(
        db,
        event_type="engagement.created",
        entity_type="engagement",
        entity_id=engagement.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary=f"engagement {engagement.name} created",
    )
    return engagement


@router.get("/clients/{client_id}/contracts", response_model=list[ContractOut])
def list_contracts(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> list[Contract]:
    _get_client(db, client_id, principal)
    return list(
        db.execute(
            select(Contract).where(Contract.client_id == client_id).order_by(Contract.created_at)
        ).scalars()
    )


@router.post("/clients/{client_id}/contracts", response_model=ContractOut, status_code=201)
def create_contract(
    client_id: uuid.UUID,
    payload: ContractCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:controlled_write")),
) -> Contract:
    _get_client(db, client_id, principal)
    contract = Contract(tenant_id=client_id, client_id=client_id, **payload.model_dump())
    db.add(contract)
    db.flush()
    audit.record(
        db,
        event_type="contract.created",
        entity_type="contract",
        entity_id=contract.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary=f"contract {contract.contract_number} created",
    )
    return contract


@router.get("/clients/{client_id}/services", response_model=list[ServiceScopeOut])
@router.get("/clients/{client_id}/service-scopes", response_model=list[ServiceScopeOut])
def list_service_scopes(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> list[ServiceScope]:
    _get_client(db, client_id, principal)
    return list(
        db.execute(
            select(ServiceScope).where(ServiceScope.client_id == client_id).order_by(ServiceScope.created_at)
        ).scalars()
    )


@router.post("/clients/{client_id}/service-scopes", response_model=ServiceScopeOut, status_code=201)
def create_service_scope(
    client_id: uuid.UUID,
    payload: ServiceScopeCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:controlled_write")),
) -> ServiceScope:
    _get_client(db, client_id, principal)
    if payload.engagement_id is not None:
        engagement = db.get(Engagement, payload.engagement_id)
        if engagement is None or engagement.client_id != client_id:
            raise ValidationFailure(
                "the engagement does not belong to this client",
                details={"engagement_id": str(payload.engagement_id)},
            )
    scope = ServiceScope(tenant_id=client_id, client_id=client_id, **payload.model_dump())
    db.add(scope)
    db.flush()
    audit.record(
        db,
        event_type="service_scope.created",
        entity_type="service_scope",
        entity_id=scope.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary="service scope created",
    )
    return scope


@router.get(
    "/clients/{client_id}/accounting-configuration",
    response_model=list[AccountingConfigurationOut],
)
def list_accounting_configuration(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:read")),
) -> list[ClientAccountingConfiguration]:
    _get_client(db, client_id, principal)
    return list(
        db.execute(
            select(ClientAccountingConfiguration).where(
                ClientAccountingConfiguration.client_id == client_id
            )
        ).scalars()
    )


@router.post(
    "/clients/{client_id}/accounting-configuration",
    response_model=AccountingConfigurationOut,
    status_code=201,
)
def create_accounting_configuration(
    client_id: uuid.UUID,
    payload: AccountingConfigurationCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("client:controlled_write")),
) -> ClientAccountingConfiguration:
    _get_client(db, client_id, principal)
    configuration = ClientAccountingConfiguration(
        tenant_id=client_id, client_id=client_id, **payload.model_dump()
    )
    db.add(configuration)
    db.flush()
    audit.record(
        db,
        event_type="client_accounting_configuration.created",
        entity_type="client_accounting_configuration",
        entity_id=configuration.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary="client accounting configuration created",
    )
    return configuration
