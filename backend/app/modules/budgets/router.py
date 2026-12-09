"""Budget API: the limits as data, and the approved path to raise one.

Reading the limits needs ``reporting:read``. Changing a limit is a Founder
decision that has to arrive as an approved approval request first: this module
never raises a cap on a caller's say-so, and every change is written to the
audit trail (Founder decision, 2026-12-09).
"""
from __future__ import annotations

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require
from app.core.exceptions import Forbidden, NotFound, RuleViolation
from app.approval_engine import service as approval_service
from app.modules.approvals.models import ApprovalRequest, ApprovalStatus
from app.modules.audit import service as audit
from app.modules.budgets import service
from app.modules.budgets.models import Budget
from app.modules.budgets.schemas import BudgetIncrease, BudgetIncreaseRequest, BudgetOut
from app.modules.identity.provider import Principal

router = APIRouter(prefix="/budgets", tags=["budgets"])

INCREASE_ACTION = "budget.increase"


def _get(db: Session, code: str) -> Budget:
    budget = db.execute(select(Budget).where(Budget.code == code)).scalar_one_or_none()
    if budget is None:
        raise NotFound("budget not found")
    return budget


def _spend_for(db: Session, budget: Budget) -> dict[str, str]:
    day = service.day_start()
    month = service.month_start()
    if budget.scope == "company":
        return {
            f"{budget.code}.daily": str(service.company_spend(db, day)),
            f"{budget.code}.monthly": str(service.company_spend(db, month)),
        }
    if budget.scope == "category":
        codes = service.agent_codes_in_category(db, budget.scope_key or "")
        return {
            f"{budget.code}.daily": str(service._category_spend_by_codes(db, codes, day)),
            f"{budget.code}.monthly": str(service._category_spend_by_codes(db, codes, month)),
        }
    return {
        f"{budget.code}.daily": str(_agent_spend(db, budget.scope_key or "", day)),
        f"{budget.code}.monthly": str(_agent_spend(db, budget.scope_key or "", month)),
    }


def _agent_spend(db: Session, agent_code: str, since) -> Decimal:
    from app.modules.agents.models import AgentRole

    role_id = db.execute(select(AgentRole.id).where(AgentRole.agent_code == agent_code)).scalar_one_or_none()
    if role_id is None:
        return Decimal("0")
    return service.agent_spend(db, role_id, since)


def _state(db: Session, budget: Budget) -> str:
    spend = _spend_for(db, budget)
    state = service.OK
    for window, limit in (("daily", budget.daily_limit), ("monthly", budget.monthly_limit)):
        if limit is None:
            continue
        amount = Decimal(spend[f"{budget.code}.{window}"])
        current = service._state_for(amount, limit, budget)
        if service.STATE_ORDER[current] > service.STATE_ORDER[state]:
            state = current
    return state


@router.get("", response_model=list[BudgetOut])
def list_budgets(
    db: Session = Depends(get_db), principal: Principal = Depends(require("reporting:read"))
) -> list[BudgetOut]:
    rows = db.execute(select(Budget).order_by(Budget.code)).scalars().all()
    return [
        BudgetOut(
            code=row.code,
            scope=row.scope,
            scope_key=row.scope_key,
            currency=row.currency,
            per_run_limit=row.per_run_limit,
            daily_limit=row.daily_limit,
            monthly_limit=row.monthly_limit,
            max_retries=row.max_retries,
            max_tool_calls=row.max_tool_calls,
            warn_threshold_pct=row.warn_threshold_pct,
            throttle_threshold_pct=row.throttle_threshold_pct,
            hard_stop_threshold_pct=row.hard_stop_threshold_pct,
            active=row.active,
            source_reference=row.source_reference,
            spend=_spend_for(db, row),
            state=_state(db, row),
        )
        for row in rows
    ]


@router.post("/{code}/request-increase")
def request_increase(
    code: str,
    payload: BudgetIncreaseRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("approval:prepare")),
) -> dict:
    """Raise an approval request; the cap changes only once it is approved."""
    budget = _get(db, code)
    request = approval_service.create_request(
        db,
        activity="Budget increase",
        approval_type="founder",
        requested_action=INCREASE_ACTION,
        target_type="budget",
        target_id=budget.code,
        tenant_id=None,
        amount=payload.new_limit,
        currency=budget.currency,
        risk_level="financial",
        evidence={
            "field": payload.field,
            "current": str(getattr(budget, payload.field)),
            "requested": str(payload.new_limit),
            "reason": payload.reason,
        },
        approver_type="founder",
        requested_by_user_id=principal.user_id,
    )
    db.add(request)
    db.flush()
    audit.record(
        db,
        event_type="budget.increase_requested",
        entity_type="budget",
        entity_id=budget.code,
        actor_user_id=principal.user_id,
        summary=f"budget increase requested: {code} {payload.field} -> {payload.new_limit}",
    )
    return {"approval_request_id": str(request.id), "status": request.status.value}


@router.post("/{code}/increase", response_model=BudgetOut)
def increase(
    code: str,
    payload: BudgetIncrease,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("reporting:controlled_write")),
) -> BudgetOut:
    """Apply an approved increase. No approval, no change."""
    if not principal.is_founder:
        raise Forbidden("only the founder may change a budget limit")
    budget = _get(db, code)
    try:
        request_id = uuid.UUID(payload.approval_request_id)
    except ValueError:
        raise RuleViolation("approval_request_id must be a UUID")
    request = db.get(ApprovalRequest, request_id)
    if request is None:
        raise NotFound("approval request not found")
    if request.status is not ApprovalStatus.APPROVED:
        raise RuleViolation(
            "the approval request is not approved; a budget limit cannot be raised without one",
            details={"status": request.status.value},
        )
    if request.target_type != "budget" or request.target_id != budget.code:
        raise RuleViolation("the approval request does not cover this budget")
    if request.amount is None or Decimal(request.amount) != Decimal(payload.new_limit):
        raise RuleViolation(
            "the approved amount does not match the requested limit",
            details={"approved": str(request.amount), "requested": str(payload.new_limit)},
        )

    previous = getattr(budget, payload.field)
    setattr(budget, payload.field, payload.new_limit)
    audit.record(
        db,
        event_type="budget.increase_applied",
        entity_type="budget",
        entity_id=budget.code,
        actor_user_id=principal.user_id,
        summary=f"budget {code} {payload.field}: {previous} -> {payload.new_limit}",
        payload={"approval_request_id": str(request.id)},
    )
    db.flush()
    return BudgetOut(
        code=budget.code,
        scope=budget.scope,
        scope_key=budget.scope_key,
        currency=budget.currency,
        per_run_limit=budget.per_run_limit,
        daily_limit=budget.daily_limit,
        monthly_limit=budget.monthly_limit,
        max_retries=budget.max_retries,
        max_tool_calls=budget.max_tool_calls,
        warn_threshold_pct=budget.warn_threshold_pct,
        throttle_threshold_pct=budget.throttle_threshold_pct,
        hard_stop_threshold_pct=budget.hard_stop_threshold_pct,
        active=budget.active,
        source_reference=budget.source_reference,
        spend=_spend_for(db, budget),
        state=_state(db, budget),
    )
