"""Budget evaluation: spend measured from cost records, limits read from data.

Every check answers one question with numbers taken from the database: what has
this scope spent in the window, and where does that put it against its limit.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, time, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agent_runtime.models import AgentRun, CostRecord, UsageRecord
from app.core.config import settings
from app.modules.agents.models import AgentVersion
from app.modules.budgets.models import Budget

OK = "ok"
WARN = "warn"
THROTTLE = "throttle"
HARD_STOP = "hard_stop"

STATE_ORDER = {OK: 0, WARN: 1, THROTTLE: 2, HARD_STOP: 3}


def day_start(now: datetime | None = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    return datetime.combine(now.date(), time.min, tzinfo=timezone.utc)


def month_start(now: datetime | None = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    return datetime(now.year, now.month, 1, tzinfo=timezone.utc)


def company_spend(db: Session, since: datetime) -> Decimal:
    total = db.execute(
        select(func.coalesce(func.sum(CostRecord.amount), 0)).where(CostRecord.recorded_at >= since)
    ).scalar_one()
    return Decimal(str(total))


def agent_spend(db: Session, agent_role_id: uuid.UUID, since: datetime) -> Decimal:
    total = db.execute(
        select(func.coalesce(func.sum(CostRecord.amount), 0))
        .join(UsageRecord, UsageRecord.id == CostRecord.usage_record_id)
        .join(AgentRun, AgentRun.id == UsageRecord.agent_run_id)
        .where(AgentRun.agent_role_id == agent_role_id, CostRecord.recorded_at >= since)
    ).scalar_one()
    return Decimal(str(total))


def budgets_for(db: Session, *, agent_code: str | None = None, category: str | None = None) -> list[Budget]:
    rows = db.execute(select(Budget).where(Budget.active.is_(True))).scalars().all()
    selected: list[Budget] = []
    for row in rows:
        if row.scope == "company":
            selected.append(row)
        elif row.scope == "agent" and agent_code is not None and row.scope_key == agent_code:
            selected.append(row)
        elif row.scope == "category" and category is not None and row.scope_key == category:
            selected.append(row)
    return selected


def agent_codes_in_category(db: Session, category: str) -> list[str]:
    """Agent codes the runtime maps to a category, from the seeded role data."""
    rows = db.execute(select(AgentVersion.configuration)).scalars().all()
    codes: list[str] = []
    for configuration in rows:
        if isinstance(configuration, dict) and configuration.get("budget_category") == category:
            code = configuration.get("agent_code")
            if code:
                codes.append(str(code))
    return codes


@dataclass
class BudgetDecision:
    state: str = OK
    reasons: list[str] = field(default_factory=list)
    spend: dict[str, str] = field(default_factory=dict)
    limits: dict[str, str] = field(default_factory=dict)
    per_run_limit: Decimal | None = None
    max_tool_calls: int | None = None
    max_retries: int | None = None
    codes: list[str] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return self.state == HARD_STOP


def _state_for(spend: Decimal, limit: Decimal | None, budget: Budget) -> str:
    if limit is None or limit <= 0:
        return OK
    used = (spend / limit) * Decimal(100)
    if used >= Decimal(budget.hard_stop_threshold_pct):
        return HARD_STOP
    if used >= Decimal(budget.throttle_threshold_pct):
        return THROTTLE
    if used >= Decimal(budget.warn_threshold_pct):
        return WARN
    return OK


def evaluate(
    db: Session,
    *,
    agent_role_id: uuid.UUID,
    agent_code: str,
    category: str | None = None,
) -> BudgetDecision:
    """Worst state across every budget that applies to this agent."""
    decision = BudgetDecision()
    rows = budgets_for(db, agent_code=agent_code, category=category)
    day = day_start()
    month = month_start()

    for budget in rows:
        decision.codes.append(budget.code)
        if budget.scope == "company":
            spend_day = company_spend(db, day)
            spend_month = company_spend(db, month)
        elif budget.scope == "agent":
            spend_day = agent_spend(db, agent_role_id, day)
            spend_month = agent_spend(db, agent_role_id, month)
        else:
            codes = agent_codes_in_category(db, budget.scope_key or "")
            spend_day = _category_spend_by_codes(db, codes, day)
            spend_month = _category_spend_by_codes(db, codes, month)

        decision.spend[f"{budget.code}.daily"] = str(spend_day)
        decision.spend[f"{budget.code}.monthly"] = str(spend_month)
        if budget.daily_limit is not None:
            decision.limits[f"{budget.code}.daily"] = str(budget.daily_limit)
        if budget.monthly_limit is not None:
            decision.limits[f"{budget.code}.monthly"] = str(budget.monthly_limit)

        for spend, limit, window in (
            (spend_day, budget.daily_limit, "daily"),
            (spend_month, budget.monthly_limit, "monthly"),
        ):
            state = _state_for(spend, limit, budget)
            if STATE_ORDER[state] > STATE_ORDER[decision.state]:
                decision.state = state
            if state != OK:
                decision.reasons.append(
                    f"{budget.code} {window}: spent {spend} of {limit} ({state})"
                )

        if budget.per_run_limit is not None:
            decision.per_run_limit = budget.per_run_limit
        if budget.max_tool_calls is not None:
            decision.max_tool_calls = budget.max_tool_calls
        if budget.max_retries is not None:
            decision.max_retries = budget.max_retries

    # An agent with no budget row of its own still gets the configured default,
    # so a new agent cannot run without a ceiling.
    if not any(budget.scope == "agent" for budget in rows):
        spend_day = agent_spend(db, agent_role_id, day)
        spend_month = agent_spend(db, agent_role_id, month)
        default_daily = Decimal(str(settings.agent_daily_budget_usd))
        default_monthly = Decimal(str(settings.agent_monthly_budget_usd))
        decision.spend[f"default.{agent_code}.daily"] = str(spend_day)
        decision.spend[f"default.{agent_code}.monthly"] = str(spend_month)
        decision.limits[f"default.{agent_code}.daily"] = str(default_daily)
        decision.limits[f"default.{agent_code}.monthly"] = str(default_monthly)
        if spend_day >= default_daily:
            decision.state = HARD_STOP
            decision.reasons.append(
                f"default agent daily budget: spent {spend_day} of {default_daily}"
            )
        elif spend_month >= default_monthly:
            decision.state = HARD_STOP
            decision.reasons.append(
                f"default agent monthly budget: spent {spend_month} of {default_monthly}"
            )

    return decision


def _category_spend_by_codes(db: Session, agent_codes: list[str], since: datetime) -> Decimal:
    """Spend for a category, resolved through the roles its versions name."""
    if not agent_codes:
        return Decimal("0")
    from app.modules.agents.models import AgentRole

    total = db.execute(
        select(func.coalesce(func.sum(CostRecord.amount), 0))
        .join(UsageRecord, UsageRecord.id == CostRecord.usage_record_id)
        .join(AgentRun, AgentRun.id == UsageRecord.agent_run_id)
        .join(AgentRole, AgentRole.id == AgentRun.agent_role_id)
        .where(AgentRole.agent_code.in_(agent_codes), CostRecord.recorded_at >= since)
    ).scalar_one()
    return Decimal(str(total))
