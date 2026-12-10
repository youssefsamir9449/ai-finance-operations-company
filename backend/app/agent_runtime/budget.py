"""Budget controls (TIS-001 Part 16.3, Founder decision 2026-12-09).

The limits are data now: ``monitoring.budgets`` holds the company ceiling, the
FO-02 canary and the three agent categories, and ``app.modules.budgets.service``
measures spend against them. This module is the runtime's entry point, so the
runner does not need to know where a limit came from.

Behaviour at a threshold:

* ``warn`` (70%) - the run proceeds and the warning is recorded on the run.
* ``throttle`` (85%) - a new run is refused unless the caller marks it critical.
* ``hard_stop`` (100%) - no new run starts; the cap has to be raised through the
  approved path in ``app.modules.budgets.router``.

A limit is measured inside the tenant the task belongs to, so one client's spend
cannot throttle or stop another client's runs of the same role. The company
ceiling is the exception: it is the platform's own ceiling and covers every
tenant together.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent_runtime.models import AgentRun, CostRecord, UsageRecord
from app.core.config import settings
from app.core.exceptions import RuleViolation
from app.modules.agents.models import AgentVersion
from app.modules.budgets import service as budget_service

OK = budget_service.OK
WARN = budget_service.WARN
THROTTLE = budget_service.THROTTLE
HARD_STOP = budget_service.HARD_STOP


def _spend_since(
    db: Session, agent_role_id: uuid.UUID, since: datetime, client_id: uuid.UUID | None
) -> Decimal:
    return budget_service.agent_spend(db, agent_role_id, since, client_id=client_id)


def daily_spend(db: Session, agent_role_id: uuid.UUID, *, client_id: uuid.UUID | None) -> Decimal:
    return _spend_since(db, agent_role_id, budget_service.day_start(), client_id)


def monthly_spend(db: Session, agent_role_id: uuid.UUID, *, client_id: uuid.UUID | None) -> Decimal:
    return _spend_since(db, agent_role_id, budget_service.month_start(), client_id)


def category_of(db: Session, agent_role_id: uuid.UUID) -> str | None:
    """The budget category the agent's newest version declares, if any."""
    configuration = db.execute(
        select(AgentVersion.configuration)
        .where(AgentVersion.agent_role_id == agent_role_id)
        .order_by(AgentVersion.version_number.desc())
    ).scalars().first()
    if isinstance(configuration, dict):
        value = configuration.get("budget_category")
        return str(value) if value else None
    return None


def evaluate(
    db: Session, agent_role_id: uuid.UUID, agent_code: str, *, client_id: uuid.UUID | None
) -> budget_service.BudgetDecision:
    return budget_service.evaluate(
        db,
        agent_role_id=agent_role_id,
        agent_code=agent_code,
        client_id=client_id,
        category=category_of(db, agent_role_id),
    )


def assert_within_budget(
    db: Session,
    agent_role_id: uuid.UUID,
    agent_code: str,
    *,
    client_id: uuid.UUID | None,
    critical: bool = False,
) -> budget_service.BudgetDecision:
    """Refuse a run that would start in a tenant that has reached its limit."""
    decision = evaluate(db, agent_role_id, agent_code, client_id=client_id)
    if decision.state == HARD_STOP:
        raise RuleViolation(
            "the agent has reached its budget; the run is paused",
            details={
                "agent_code": agent_code,
                "reasons": decision.reasons,
                "spend": decision.spend,
                "limits": decision.limits,
                "budgets": decision.codes,
            },
        )
    if decision.state == THROTTLE and not critical:
        raise RuleViolation(
            "the agent is over its throttling threshold; only a critical run may start",
            details={
                "agent_code": agent_code,
                "reasons": decision.reasons,
                "spend": decision.spend,
                "limits": decision.limits,
            },
        )
    return decision


def estimate_cost(input_tokens: int, output_tokens: int) -> Decimal:
    cost = (
        Decimal(input_tokens) * Decimal(str(settings.model_input_cost_per_million))
        + Decimal(output_tokens) * Decimal(str(settings.model_output_cost_per_million))
    ) / Decimal(1_000_000)
    return cost.quantize(Decimal("0.00000001"))


__all__ = [
    "OK",
    "WARN",
    "THROTTLE",
    "HARD_STOP",
    "assert_within_budget",
    "category_of",
    "daily_spend",
    "estimate_cost",
    "evaluate",
    "monthly_spend",
]
