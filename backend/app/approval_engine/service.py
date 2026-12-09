"""Approval engine (ACOS-001 Part 8.4 workflow, Part 11.3 approval record).

The engine is deliberately separate from the actions it gates: a restricted
action asks the engine for a decision, the engine answers from persisted
records, and the action never decides for itself (Part 15.4: "The Agent cannot
authorize itself to execute an action").
"""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ApprovalRequired, Conflict, NotFound, ValidationFailure
from app.core.permissions import ApprovalType
from app.modules.approvals.models import (
    ApprovalDecision,
    ApprovalRequest,
    ApprovalStatus,
    DecisionKind,
    ExecutionStatus,
)


def payload_hash(
    *,
    requested_action: str,
    target_type: str,
    target_id: str,
    amount: Decimal | float | None = None,
    currency: str | None = None,
    beneficiary: str | None = None,
) -> str:
    """Canonical hash of the material details of an action.

    Part 8.4: "A material change to the approved details requires a new
    approval." Comparing this hash at execution time is how that rule is kept.
    """
    material = {
        "requested_action": requested_action,
        "target_type": target_type,
        "target_id": str(target_id),
        "amount": f"{Decimal(str(amount)):.4f}" if amount is not None else None,
        "currency": (currency or "").upper() or None,
        "beneficiary": beneficiary or None,
    }
    canonical = json.dumps(material, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def create_request(
    session: Session,
    *,
    activity: str,
    approval_type: ApprovalType,
    requested_action: str,
    target_type: str,
    target_id: str,
    tenant_id: uuid.UUID | None,
    amount: Decimal | float | None = None,
    currency: str | None = None,
    beneficiary: str | None = None,
    risk_level: str | None = None,
    evidence: dict | None = None,
    approver_type: str | None = None,
    requested_by_user_id: uuid.UUID | None = None,
    policy_id: uuid.UUID | None = None,
) -> ApprovalRequest:
    request = ApprovalRequest(
        activity=activity,
        approval_type=approval_type,
        requested_action=requested_action,
        target_type=target_type,
        target_id=str(target_id),
        tenant_id=tenant_id,
        amount=amount,
        currency=currency,
        beneficiary=beneficiary,
        risk_level=risk_level,
        evidence=evidence,
        approver_type=approver_type,
        requested_by_user_id=requested_by_user_id,
        policy_id=policy_id,
        payload_hash=payload_hash(
            requested_action=requested_action,
            target_type=target_type,
            target_id=target_id,
            amount=amount,
            currency=currency,
            beneficiary=beneficiary,
        ),
        status=ApprovalStatus.PENDING,
    )
    session.add(request)
    session.flush()
    return request


def get_request(session: Session, request_id: uuid.UUID) -> ApprovalRequest:
    request = session.get(ApprovalRequest, request_id)
    if request is None:
        raise NotFound("approval request not found")
    return request


def decide(
    session: Session,
    *,
    request_id: uuid.UUID,
    decision: DecisionKind,
    approver_user_id: uuid.UUID | None,
    decided_by_label: str | None = None,
    decision_reason: str | None = None,
    evidence_reference: str | None = None,
) -> ApprovalRequest:
    request = get_request(session, request_id)
    if request.status is not ApprovalStatus.PENDING:
        raise Conflict(f"approval request is already {request.status.value}")
    now = datetime.now(timezone.utc)
    session.add(
        ApprovalDecision(
            tenant_id=request.tenant_id,
            approval_request_id=request.id,
            decision=decision,
            approver_user_id=approver_user_id,
            decided_by_label=decided_by_label,
            decision_reason=decision_reason,
            evidence_reference=evidence_reference,
            authenticated_at=now,
        )
    )
    request.status = (
        ApprovalStatus.APPROVED if decision is DecisionKind.APPROVED else ApprovalStatus.REJECTED
    )
    request.resolved_at = now
    session.flush()
    return request


def require_approved(
    session: Session,
    *,
    request_id: uuid.UUID | None,
    requested_action: str,
    target_type: str,
    target_id: str,
    amount: Decimal | float | None = None,
    currency: str | None = None,
    beneficiary: str | None = None,
) -> ApprovalRequest:
    """Gate for a restricted action.

    Raises ``ApprovalRequired`` when there is no approved request, and
    ``Conflict`` when the approved details no longer match what is being
    executed.
    """
    if request_id is None:
        raise ApprovalRequired(
            "a restricted action requires an approved approval request",
            details={"requested_action": requested_action, "target_type": target_type},
        )
    request = get_request(session, request_id)
    if request.status is not ApprovalStatus.APPROVED:
        raise ApprovalRequired(
            f"approval request is {request.status.value}, not approved",
            details={"approval_request_id": str(request.id)},
        )
    if request.execution_status is ExecutionStatus.EXECUTED:
        raise Conflict("approval request has already been executed")
    expected = payload_hash(
        requested_action=requested_action,
        target_type=target_type,
        target_id=target_id,
        amount=amount,
        currency=currency,
        beneficiary=beneficiary,
    )
    if expected != request.payload_hash:
        raise Conflict(
            "the approved details changed; a new approval request is required",
            details={"approval_request_id": str(request.id)},
        )
    return request


def mark_executed(session: Session, request: ApprovalRequest) -> None:
    if request.status is not ApprovalStatus.APPROVED:
        raise ValidationFailure("only an approved request can be marked executed")
    request.execution_status = ExecutionStatus.EXECUTED
    request.executed_at = datetime.now(timezone.utc)
    session.flush()


def pending_requests(session: Session) -> list[ApprovalRequest]:
    return list(
        session.execute(
            select(ApprovalRequest)
            .where(ApprovalRequest.status == ApprovalStatus.PENDING)
            .order_by(ApprovalRequest.created_at.desc())
        ).scalars()
    )


BANK_TRANSFER_ACTION = "bank_transfer.execute"


def require_bank_transfer_approval(
    session: Session,
    *,
    request_id: uuid.UUID | None,
    amount: Decimal | float | None = None,
    currency: str | None = None,
    beneficiary: str | None = None,
    target_type: str = "bank_account",
    target_id: str = "bank_transfer",
) -> ApprovalRequest:
    """A bank transfer is blocked for every agent until a founder approves it.

    Decision taken on the founder's behalf on 9 December 2026. The document's
    matrix (Master Blueprint Part 11.2) gives a bank transfer a client approver;
    this guard is deliberately stricter, so an agent can never move money on a
    client approval alone.
    """
    request = require_approved(
        session,
        request_id=request_id,
        requested_action=BANK_TRANSFER_ACTION,
        target_type=target_type,
        target_id=target_id,
        amount=amount,
        currency=currency,
        beneficiary=beneficiary,
    )
    if request.approval_type is not ApprovalType.FOUNDER:
        raise ApprovalRequired(
            "only an explicit founder approval opens a bank transfer",
            details={
                "approval_request_id": str(request.id),
                "approval_type": request.approval_type.value,
            },
        )
    return request
