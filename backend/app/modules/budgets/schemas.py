"""Budget API bodies (Founder decision, 2026-12-09).

``spend`` and ``limits`` are keyed by window (``<code>.daily``), so a reader can
compare them without guessing which window a number belongs to.
"""
from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


class BudgetOut(BaseModel):
    code: str
    scope: str
    scope_key: str | None
    currency: str
    per_run_limit: Decimal | None
    daily_limit: Decimal | None
    monthly_limit: Decimal | None
    max_retries: int | None
    max_tool_calls: int | None
    warn_threshold_pct: int
    throttle_threshold_pct: int
    hard_stop_threshold_pct: int
    active: bool
    source_reference: str | None
    spend: dict[str, str] = {}
    state: str

    model_config = {"from_attributes": True}


class BudgetIncreaseRequest(BaseModel):
    field: str = Field(pattern="^(daily_limit|monthly_limit|per_run_limit)$")
    new_limit: Decimal = Field(gt=0)
    reason: str = Field(min_length=1, max_length=500)


class BudgetIncrease(BaseModel):
    field: str = Field(pattern="^(daily_limit|monthly_limit|per_run_limit)$")
    new_limit: Decimal = Field(gt=0)
    approval_request_id: str
