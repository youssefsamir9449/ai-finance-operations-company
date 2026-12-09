"""Approval APIs (ACOS-001 Module ACOS-08, Part 8.3/8.4, Part 11.1)."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require
from app.core.deps import ensure_tenant_access
from app.core.exceptions import Conflict, Forbidden, NotFound, ValidationFailure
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
    ApprovalAction,
    ApprovalQueueOut,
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
    # A client user can only raise an approval inside their own tenant. The shared
    # guard answers the same question as every other route, so the refusal looks
    # the same here as everywhere else instead of being a special case.
    if payload.tenant_id is not None:
        ensure_tenant_access(principal, payload.tenant_id)
    tenant_id = payload.tenant_id if principal.corporate_scope else principal.tenant_id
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
        risk_level=payload.risk_level,
        evidence=payload.evidence,
        approver_type=payload.approver_type,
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


QUEUES: dict[str, dict] = {
    # TIS-001 Part 8.3 Screen F-07 names five approval queues. Three map onto the
    # stated approval types; the last two use target_type, whose vocabulary no
    # document fixes, so the codes below are this project's convention.
    "founder_decisions": {"approval_types": ["founder"], "requires_amount": False},
    "corporate_financial_commitments": {"approval_types": ["founder"], "requires_amount": True},
    "client_approval_requests": {
        "approval_types": ["client", "external_professional"],
        "requires_amount": False,
    },
    "agent_activation_approvals": {"target_types": ["agent_version"]},
    "production_change_approvals": {"target_types": ["production_change"]},
}


@router.get("/approvals/queues", response_model=list[ApprovalQueueOut])
def approval_queues(
    status: ApprovalStatus = Query(default=ApprovalStatus.PENDING),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("approval:read")),
) -> list[ApprovalQueueOut]:
    """The Founder's approval queues (TIS-001 Part 8.3 Screen F-07)."""
    if not principal.corporate_scope:
        raise Forbidden("the approval queues are the founder's view")
    statement = select(ApprovalRequest).where(ApprovalRequest.status == status)
    requests = list(db.execute(statement.order_by(ApprovalRequest.created_at.desc())).scalars())
    queues: list[ApprovalQueueOut] = []
    for name, rule in QUEUES.items():
        if "target_types" in rule:
            items = [r for r in requests if r.target_type in rule["target_types"]]
        else:
            items = [
                r
                for r in requests
                if r.approval_type.value in rule["approval_types"]
                and (not rule["requires_amount"] or r.amount is not None)
            ]
        queues.append(
            ApprovalQueueOut(
                queue=name,
                count=len(items),
                requests=[ApprovalRequestOut.model_validate(r) for r in items],
            )
        )
    return queues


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
            .order_by(ApprovalDecision.authenticated_at)
        ).scalars()
    )


def _is_external_professional(db: Session, principal: Principal) -> bool:
    from app.modules.identity.models import ClientUser

    row = db.execute(
        select(ClientUser).where(
            ClientUser.user_id == principal.user_id,
            ClientUser.client_role == "external_professional",
        )
    ).scalar_one_or_none()
    return row is not None


def _authorize_decision(request: ApprovalRequest, principal: Principal, db: Session) -> None:
    """Who may decide which approval type (Master Blueprint Part 11.2)."""
    if request.approval_type is ApprovalType.FOUNDER and not principal.is_founder:
        raise Forbidden("only the founder can decide a founder approval")
    if request.approval_type is ApprovalType.CLIENT:
        # The founder is not a substitute for the client's own decision-maker.
        if principal.corporate_scope or principal.tenant_id != request.tenant_id:
            raise Forbidden("a client approval must be decided inside the client tenant")
    if request.approval_type is ApprovalType.EXTERNAL_PROFESSIONAL:
        # Milestone 4 decision: an external professional is a client user whose
        # client_users.client_role is external_professional.
        if not _is_external_professional(db, principal):
            raise Forbidden(
                "only an external professional identity can decide this approval"
            )
    # Segregation of duties: whoever raised the request may not decide it.
    if request.requested_by_user_id is not None and request.requested_by_user_id == principal.user_id:
        raise Forbidden("a requester may not decide their own approval request")


def _expire_if_due(db: Session, request: ApprovalRequest) -> None:
    if (
        request.status is ApprovalStatus.PENDING
        and request.expires_at is not None
        and request.expires_at <= datetime.now(timezone.utc)
    ):
        request.status = ApprovalStatus.EXPIRED
        request.resolved_at = datetime.now(timezone.utc)
        db.flush()
        raise Conflict("the approval request has expired")


def _decide(
    db: Session,
    request: ApprovalRequest,
    principal: Principal,
    decision: DecisionKind,
    payload: ApprovalAction | None,
    event: str,
) -> ApprovalRequest:
    if payload is not None and payload.payload_hash and payload.payload_hash != request.payload_hash:
        raise Conflict(
            "the payload no longer matches this approval; a new approval is required",
            details={"expected": request.payload_hash, "received": payload.payload_hash},
        )
    approval_service.decide(
        db,
        request_id=request.id,
        decision=decision,
        approver_user_id=principal.user_id,
        decided_by_label=principal.email,
        decision_reason=payload.decision_reason if payload else None,
        evidence_reference=payload.evidence_reference if payload else None,
    )
    audit.record(
        db,
        event_type=event,
        entity_type="approval_request",
        entity_id=request.id,
        tenant_id=request.tenant_id,
        actor_user_id=principal.user_id,
        summary=f"{decision.value}: {request.activity}",
        payload={"decision": decision.value},
    )
    db.refresh(request)
    return request


@router.post("/approvals/{request_id}/approve", response_model=ApprovalRequestOut)
def approve_request(
    request_id: uuid.UUID,
    payload: ApprovalAction | None = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("approval:controlled_write")),
) -> ApprovalRequest:
    """Approve the exact action the request names (TIS-001 Part 6.9)."""
    request = _get_request(db, request_id, principal)
    _authorize_decision(request, principal, db)
    _expire_if_due(db, request)
    return _decide(db, request, principal, DecisionKind.APPROVED, payload, "approval.approved")


@router.post("/approvals/{request_id}/reject", response_model=ApprovalRequestOut)
def reject_request(
    request_id: uuid.UUID,
    payload: ApprovalAction | None = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("approval:controlled_write")),
) -> ApprovalRequest:
    request = _get_request(db, request_id, principal)
    _authorize_decision(request, principal, db)
    _expire_if_due(db, request)
    return _decide(db, request, principal, DecisionKind.REJECTED, payload, "approval.rejected")


@router.post("/approvals/{request_id}/expire", response_model=ApprovalRequestOut)
def expire_request(
    request_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("approval:controlled_write")),
) -> ApprovalRequest:
    """Expire a pending approval (TIS-001 Part 6.9).

    An approval past its ``expires_at`` can be expired by any authorized
    approver; before then only the founder may retire it early.
    """
    request = _get_request(db, request_id, principal)
    _authorize_decision(request, principal, db)
    if request.status is not ApprovalStatus.PENDING:
        raise Conflict(f"approval request is already {request.status.value}")
    now = datetime.now(timezone.utc)
    if (request.expires_at is None or request.expires_at > now) and not principal.is_founder:
        raise Forbidden("only the founder can expire an approval before its expiry time")
    request.status = ApprovalStatus.EXPIRED
    request.resolved_at = now
    db.flush()
    audit.record(
        db,
        event_type="approval.expired",
        entity_type="approval_request",
        entity_id=request.id,
        tenant_id=request.tenant_id,
        actor_user_id=principal.user_id,
        summary=f"expired: {request.activity}",
    )
    db.refresh(request)
    return request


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
        # Milestone 4 decision: an external professional is a client user whose
        # client_users.client_role is external_professional.
        if not _is_external_professional(db, principal):
            raise Forbidden(
                "only an external professional identity can decide this approval"
            )
    # Segregation of duties: whoever raised the request may not decide it.
    if request.requested_by_user_id is not None and request.requested_by_user_id == principal.user_id:
        raise Forbidden("a requester may not decide their own approval request")
    approval_service.decide(
        db,
        request_id=request.id,
        decision=payload.decision,
        approver_user_id=principal.user_id,
        decided_by_label=principal.email,
        decision_reason=payload.decision_reason,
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
