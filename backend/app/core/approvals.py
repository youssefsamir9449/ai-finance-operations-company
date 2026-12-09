"""The one check every controlled action makes on an approval request.

TIS-001 Part 7.3: an approval is bound to the exact action. An approval that is
pending, rejected, expired, or that names another target authorizes nothing, so
each controlled action runs this before it changes anything.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import ApprovalRequired, NotFound, RuleViolation
from app.modules.approvals.models import ApprovalRequest, ApprovalStatus


def approved_request(
    db: Session,
    request_id: uuid.UUID,
    *,
    target_type: str,
    target_id: uuid.UUID,
    action: str,
) -> ApprovalRequest:
    request = db.get(ApprovalRequest, request_id)
    if request is None:
        raise NotFound("approval request not found")
    if request.status is not ApprovalStatus.APPROVED:
        raise ApprovalRequired(
            f"the approval request is {request.status.value}; {action} cannot proceed without an approved one",
            details={"status": request.status.value},
        )
    if request.expires_at is not None and request.expires_at <= datetime.now(timezone.utc):
        raise ApprovalRequired(
            f"the approval request has expired; {action} needs a current approval",
            details={"expires_at": request.expires_at.isoformat()},
        )
    if request.target_type != target_type or request.target_id != str(target_id):
        raise RuleViolation(
            f"the approval request does not cover this {target_type.replace('_', ' ')}",
            details={"approved_target": f"{request.target_type}:{request.target_id}"},
        )
    return request
