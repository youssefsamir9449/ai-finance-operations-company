"""Spend limits as data (Founder decision, 2026-12-09).

A budget row is a limit for one scope: the company, one agent role, or one
agent category. The numbers come from the founder's decision and are seeded
from ``app/shared/seed/data/budgets.json``; nothing here invents a limit.

Thresholds are percentages of a limit: 70 warns, 85 throttles new work, 100 is
a hard stop. A limit with no daily or monthly value is simply not checked.
"""
from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import Boolean, CHAR, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Budget(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "budgets"
    __table_args__ = (
        UniqueConstraint("code", name="uq_budget_code"),
        {"schema": "monitoring"},
    )

    code: Mapped[str] = mapped_column(String(64), nullable=False)
    scope: Mapped[str] = mapped_column(String(20), nullable=False)  # company | agent | category
    scope_key: Mapped[str | None] = mapped_column(String(64))
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False, default="USD")
    per_run_limit: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    daily_limit: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    monthly_limit: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    max_retries: Mapped[int | None] = mapped_column(Integer)
    max_tool_calls: Mapped[int | None] = mapped_column(Integer)
    warn_threshold_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=70)
    throttle_threshold_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=85)
    hard_stop_threshold_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    source_reference: Mapped[str | None] = mapped_column(String(200))
