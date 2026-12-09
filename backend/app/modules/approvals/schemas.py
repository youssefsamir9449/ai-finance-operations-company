from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.core.permissions import ApprovalType, AuthorityLevel
from app.modules.approvals.models import ApprovalStatus, DecisionKind, ExecutionStatus
from app.shared.schemas import TimestampedOut


class ApprovalPolicyOut(TimestampedOut):
    activity: str
    preparing_agent: str
    reviewing_agent: str
    approval_authority: str
    approval_type: ApprovalType | None
    authority_level: AuthorityLevel | None
    source_reference: str | None


class ApprovalRequestCreate(BaseModel):
    activity: str = Field(min_length=1, max_length=200)
    approval_type: ApprovalType
    requested_action: str = Field(min_length=1, max_length=200)
    target_type: str = Field(min_length=1, max_length=120)
    target_id: str = Field(min_length=1, max_length=120)
    tenant_id: uuid.UUID | None = None
    amount: Decimal | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    beneficiary: str | None = Field(default=None, max_length=300)
    risk_level: str | None = Field(default=None, max_length=64)
    requested_action: str | None = None
    evidence: dict | None = None
    approver_type: str | None = Field(default=None, max_length=200)
    policy_id: uuid.UUID | None = None


class DecisionCreate(BaseModel):
    decision: DecisionKind
    decision_reason: str | None = None
    evidence_reference: str | None = Field(default=None, max_length=300)


class ApprovalRequestOut(TimestampedOut):
    tenant_id: uuid.UUID | None
    activity: str
    policy_id: uuid.UUID | None
    approval_type: ApprovalType
    requested_action: str
    target_type: str
    target_id: str
    amount: Decimal | None
    currency: str | None
    beneficiary: str | None
    risk_level: str | None
    requested_action: str | None
    evidence: dict | None
    status: ApprovalStatus
    approver_type: str | None
    requested_by_user_id: uuid.UUID | None
    requesting_agent_role_id: uuid.UUID | None
    payload_hash: str
    resolved_at: datetime | None
    execution_status: ExecutionStatus
    executed_at: datetime | None


class ApprovalDecisionOut(TimestampedOut):
    approval_request_id: uuid.UUID
    decision: DecisionKind
    approver_user_id: uuid.UUID | None
    decided_by_label: str | None
    decision_reason: str | None
    evidence_reference: str | None
    authenticated_at: datetime


class ApprovalAction(BaseModel):
    """Body of an approve/reject call (TIS-001 Part 6.9, Part 7.3).

    ``payload_hash`` is optional; when supplied it must match the hash stored on
    the request, which is how a modified payload stops an existing approval from
    authorizing execution.
    """

    decision_reason: str | None = Field(default=None, max_length=2000)
    evidence_reference: str | None = Field(default=None, max_length=300)
    payload_hash: str | None = Field(default=None, min_length=16, max_length=64)


class ApprovalQueueOut(BaseModel):
    """One Screen F-07 queue: its name, size and the requests in it."""

    queue: str
    count: int
    requests: list[ApprovalRequestOut] = []
