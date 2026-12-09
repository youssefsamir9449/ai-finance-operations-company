"""Budget controls (TIS-001 Part 16.3).

Daily and monthly spend per agent role, plus the run limits the runner enforces:
maximum model calls and maximum execution time.
"""
from __future__ import annotations

import uuid
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agent_runtime.models import AgentRun, CostRecord, UsageRecord
from app.core.config import settings
from app.core.exceptions import RuleViolation
from app.modules.agents.models import AgentVersion


def _spend_since(db: Session, agent_role_id: uuid.UUID, since: datetime) -> Decimal:
    total = db.execute(
        select(func.coalesce(func.sum(CostRecord.amount), 0))
        .join(UsageRecord, UsageRecord.id == CostRecord.usage_record_id)
        .join(AgentRun, AgentRun.id == UsageRecord.agent_run_id)
        .join(AgentVersion, AgentVersion.id == AgentRun.agent_version_id)
        .where(
            AgentVersion.agent_role_id == agent_role_id,
            CostRecord.recorded_at >= since,
        )
    ).scalar_one()
    return Decimal(str(total))


def daily_spend(db: Session, agent_role_id: uuid.UUID) -> Decimal:
    start = datetime.combine(datetime.now(timezone.utc).date(), time.min, tzinfo=timezone.utc)
    return _spend_since(db, agent_role_id, start)


def monthly_spend(db: Session, agent_role_id: uuid.UUID) -> Decimal:
    now = datetime.now(timezone.utc)
    start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
    return _spend_since(db, agent_role_id, start)


def assert_within_budget(db: Session, agent_role_id: uuid.UUID, agent_code: str) -> None:
    daily = daily_spend(db, agent_role_id)
    if daily >= Decimal(str(settings.agent_daily_budget_usd)):
        raise RuleViolation(
            "the agent has reached its daily budget; the run is paused",
            details={"agent_code": agent_code, "daily_spend": str(daily),
                     "daily_budget": settings.agent_daily_budget_usd},
        )
    monthly = monthly_spend(db, agent_role_id)
    if monthly >= Decimal(str(settings.agent_monthly_budget_usd)):
        raise RuleViolation(
            "the agent has reached its monthly budget; the run is paused",
            details={"agent_code": agent_code, "monthly_spend": str(monthly),
                     "monthly_budget": settings.agent_monthly_budget_usd},
        )


def estimate_cost(input_tokens: int, output_tokens: int) -> Decimal:
    cost = (
        Decimal(input_tokens) * Decimal(str(settings.model_input_cost_per_million))
        + Decimal(output_tokens) * Decimal(str(settings.model_output_cost_per_million))
    ) / Decimal(1_000_000)
    return cost.quantize(Decimal("0.00000001"))
