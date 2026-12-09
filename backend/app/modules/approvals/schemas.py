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
    risk_classification: str | None = Field(default=None, max_length=64)
    proposed_action: str | None = None
    evidence: dict | None = None
    required_decider: str | None = Field(default=None, max_length=200)
    policy_id: uuid.UUID | None = None


class DecisionCreate(BaseModel):
    decision: DecisionKind
    rationale: str | None = None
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
    risk_classification: str | None
    proposed_action: str | None
    evidence: dict | None
    status: ApprovalStatus
    required_decider: str | None
    requested_by_user_id: uuid.UUID | None
    requesting_agent_role_id: uuid.UUID | None
    fingerprint: str
    decided_at: datetime | None
    execution_status: ExecutionStatus
    executed_at: datetime | None


class ApprovalDecisionOut(TimestampedOut):
    approval_request_id: uuid.UUID
    decision: DecisionKind
    decided_by_user_id: uuid.UUID | None
    decided_by_label: str | None
    rationale: str | None
    evidence_reference: str | None
    decided_at: datetime
