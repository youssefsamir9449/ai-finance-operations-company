"""Approval APIs (ACOS-001 Module ACOS-08, Part 8.3/8.4, Part 11.1)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require
from app.core.exceptions import Forbidden, NotFound, ValidationFailure
from app.modules.identity.provider import Principal
from app.core.permissions import ApprovalType
from app.core.database import get_db
from app.modules.approvals.models import (
    ApprovalDecision,
    ApprovalPolicy,
    ApprovalRequest,
    ApprovalStatus,
    DecisionKind,
)
from app.modules.approvals.schemas import (
    ApprovalDecisionOut,
    ApprovalPolicyOut,
    ApprovalRequestCreate,
    ApprovalRequestOut,
    DecisionCreate,
)
from app.approval_engine import service as approval_service
from app.modules.audit import service as audit

router = APIRouter(tags=["approval"])


def _get_request(db: Session, request_id: uuid.UUID, principal: Principal) -> ApprovalRequest:
    request = db.get(ApprovalRequest, request_id)
    if request is None:
        raise NotFound("approval request not found")
    if not principal.corporate_scope:
        if request.tenant_id is None or request.tenant_id != principal.tenant_id:
            raise NotFound("approval request not found")
    return request


@router.get("/approval-policies", response_model=list[ApprovalPolicyOut])
def list_policies(
    db: Session = Depends(get_db), principal: Principal = Depends(require("approval:read"))
) -> list[ApprovalPolicy]:
    return list(db.execute(select(ApprovalPolicy).order_by(ApprovalPolicy.activity)).scalars())


@router.post("/approvals", response_model=ApprovalRequestOut, status_code=201)
def create_approval(
    payload: ApprovalRequestCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("approval:prepare")),
) -> ApprovalRequest:
    if payload.policy_id is not None and db.get(ApprovalPolicy, payload.policy_id) is None:
        raise NotFound("approval policy not found")
    tenant_id = payload.tenant_id
    if not principal.corporate_scope:
        # A client user can only raise approvals inside their own tenant.
        tenant_id = principal.tenant_id
        if payload.tenant_id is not None and payload.tenant_id != principal.tenant_id:
            raise Forbidden("cannot raise an approval for another tenant")
    if payload.approval_type is ApprovalType.CLIENT and tenant_id is None:
        raise ValidationFailure("a client approval requires a tenant_id")
    request = approval_service.create_request(
        db,
        activity=payload.activity,
        approval_type=payload.approval_type,
        requested_action=payload.requested_action,
        target_type=payload.target_type,
        target_id=payload.target_id,
        tenant_id=tenant_id,
        amount=payload.amount,
        currency=payload.currency,
        beneficiary=payload.beneficiary,
        risk_classification=payload.risk_classification,
        proposed_action=payload.proposed_action,
        evidence=payload.evidence,
        required_decider=payload.required_decider,
        requested_by_user_id=principal.user_id,
        policy_id=payload.policy_id,
    )
    audit.record(
        db,
        event_type="approval.requested",
        entity_type="approval_request",
        entity_id=request.id,
        tenant_id=request.tenant_id,
        actor_user_id=principal.user_id,
        summary=f"approval requested: {request.activity}",
        payload={"requested_action": request.requested_action, "target_id": request.target_id},
    )
    return request


@router.get("/approvals", response_model=list[ApprovalRequestOut])
def list_approvals(
    status: ApprovalStatus | None = Query(default=None),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("approval:read")),
) -> list[ApprovalRequest]:
    statement = select(ApprovalRequest).order_by(ApprovalRequest.created_at.desc())
    if status is not None:
        statement = statement.where(ApprovalRequest.status == status)
    if not principal.corporate_scope:
        statement = statement.where(ApprovalRequest.tenant_id == principal.tenant_id)
    return list(db.execute(statement).scalars())


@router.get("/approvals/{request_id}", response_model=ApprovalRequestOut)
def get_approval(
    request_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("approval:read")),
) -> ApprovalRequest:
    return _get_request(db, request_id, principal)


@router.get("/approvals/{request_id}/decisions", response_model=list[ApprovalDecisionOut])
def list_decisions(
    request_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("approval:read")),
) -> list[ApprovalDecision]:
    _get_request(db, request_id, principal)
    return list(
        db.execute(
            select(ApprovalDecision)
            .where(ApprovalDecision.approval_request_id == request_id)
            .order_by(ApprovalDecision.decided_at)
        ).scalars()
    )


@router.post("/approvals/{request_id}/decide", response_model=ApprovalRequestOut)
def decide_approval(
    request_id: uuid.UUID,
    payload: DecisionCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("approval:controlled_write")),
) -> ApprovalRequest:
    """Record a decision, enforcing who may decide which approval type."""
    request = _get_request(db, request_id, principal)
    if request.approval_type is ApprovalType.FOUNDER and not principal.is_founder:
        raise Forbidden("only the founder can decide a founder approval")
    if request.approval_type is ApprovalType.CLIENT:
        # Master Blueprint Part 11.2: the founder is not a substitute for the
        # client's own authorized decision-maker.
        if principal.corporate_scope or principal.tenant_id != request.tenant_id:
            raise Forbidden("a client approval must be decided inside the client tenant")
    if request.approval_type is ApprovalType.EXTERNAL_PROFESSIONAL:
        raise Forbidden(
            "external professional approvals require an external professional identity, "
            "which Phase 1 does not provision"
        )
    approval_service.decide(
        db,
        request_id=request.id,
        decision=payload.decision,
        decided_by_user_id=principal.user_id,
        decided_by_label=principal.email,
        rationale=payload.rationale,
        evidence_reference=payload.evidence_reference,
    )
    audit.record(
        db,
        event_type="approval.decided",
        entity_type="approval_request",
        entity_id=request.id,
        tenant_id=request.tenant_id,
        actor_user_id=principal.user_id,
        summary=f"{payload.decision.value}: {request.activity}",
        payload={"decision": payload.decision.value},
    )
    db.refresh(request)
    return request
