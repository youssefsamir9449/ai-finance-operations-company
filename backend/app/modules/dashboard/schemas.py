"""Response bodies for the dashboard API (TIS-001 Part 6.12).

Each field is a measured value. ``windows`` carries the exact instants the
rolling windows start at, so a reader never has to guess what "today" means.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class StatusCountOut(BaseModel):
    total: int
    by_status: dict[str, int] = {}


class TaskSummaryOut(BaseModel):
    total: int
    by_status: dict[str, int] = {}
    open: int
    overdue: int


class ApprovalSummaryOut(BaseModel):
    pending: int
    by_type: dict[str, int] = {}
    oldest_pending_at: datetime | None
    decided: int


class ExceptionSummaryOut(BaseModel):
    total: int
    unresolved: int
    by_severity: dict[str, int] = {}
    by_status: dict[str, int] = {}


class CostSummaryOut(BaseModel):
    currency: str | None
    today: Decimal
    last_7_days: Decimal
    this_month: Decimal
    by_currency_this_month: dict[str, str] = {}
    input_tokens_this_month: int
    output_tokens_this_month: int
    runs_today: int
    windows: dict[str, datetime]


class SystemHealthOut(BaseModel):
    database: str
    kill_switches_engaged: list[str] = []
    kill_switch_count: int


class CompanyOverviewOut(BaseModel):
    generated_at: datetime
    organization_name: str | None
    departments: int
    agents: StatusCountOut
    agent_instances: int
    clients: StatusCountOut
    tasks: TaskSummaryOut
    approvals: ApprovalSummaryOut
    exceptions: ExceptionSummaryOut
    costs: CostSummaryOut
    system_health: SystemHealthOut


class AgentPerformanceOut(BaseModel):
    generated_at: datetime
    roles: StatusCountOut
    runs_by_status: dict[str, int] = {}
    runs_last_24h: int
    runs_last_7_days: int
    failures_last_7_days: int
