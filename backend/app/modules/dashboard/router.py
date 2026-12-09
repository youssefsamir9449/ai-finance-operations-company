"""Dashboard API (TIS-001 Part 6.12).

Every number is a count or a sum read from the database at request time; none
of it is cached, estimated or derived from a document. The company overview is
the Founder screen F-01 ("one dashboard that shows the whole company"), so the
endpoints refuse a caller without corporate scope rather than silently showing a
partial count.

Windows are stated in the response instead of being implied: ``today`` starts at
00:00 UTC, ``last_7_days`` and ``this_month`` are relative to the request time.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require
from app.core.exceptions import Forbidden
from app.modules.agents.models import AgentInstance, AgentRole
from app.modules.approvals.models import ApprovalRequest, ApprovalStatus
from app.modules.clients.models import Client
from app.modules.dashboard.schemas import (
    AgentPerformanceOut,
    ApprovalSummaryOut,
    CompanyOverviewOut,
    CostSummaryOut,
    ExceptionSummaryOut,
    StatusCountOut,
    SystemHealthOut,
    TaskSummaryOut,
)
from app.modules.exceptions.models import ExceptionRecord
from app.modules.identity.provider import Principal
from app.modules.organization.models import Department, Organization
from app.modules.tasks.models import Task, TaskStatus
from app.agent_runtime.models import AgentRun, CostRecord, UsageRecord
from app.security_engine import kill_switch

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

# Tasks still moving through the pipeline. A terminal task is completed, failed
# or cancelled (TIS-001 Part 4.3 E task lifecycle).
OPEN_TASK_STATES = (
    TaskStatus.PENDING,
    TaskStatus.READY,
    TaskStatus.ASSIGNED,
    TaskStatus.IN_PROGRESS,
    TaskStatus.WAITING_HANDOFF,
    TaskStatus.INTERRUPTED,
)


def _require_corporate(principal: Principal) -> None:
    if not principal.corporate_scope:
        raise Forbidden("the company dashboard is the founder's view")


def _status_counts(db: Session, model, column) -> StatusCountOut:
    rows = db.execute(select(column, func.count()).group_by(column)).all()
    by_status: dict[str, int] = {}
    total = 0
    for value, count in rows:
        key = getattr(value, "value", value) or "unspecified"
        by_status[str(key)] = int(count)
        total += int(count)
    return StatusCountOut(total=total, by_status=by_status)


def _task_summary(db: Session) -> TaskSummaryOut:
    counts = _status_counts(db, Task, Task.status)
    open_count = sum(counts.by_status.get(state.value, 0) for state in OPEN_TASK_STATES)
    now = datetime.now(timezone.utc)
    overdue = db.execute(
        select(func.count())
        .select_from(Task)
        .where(Task.due_at.is_not(None), Task.due_at < now, Task.status.in_(OPEN_TASK_STATES))
    ).scalar_one()
    return TaskSummaryOut(
        total=counts.total,
        by_status=counts.by_status,
        open=open_count,
        overdue=int(overdue),
    )


def _approval_summary(db: Session) -> ApprovalSummaryOut:
    pending = db.execute(
        select(ApprovalRequest).where(ApprovalRequest.status == ApprovalStatus.PENDING)
    ).scalars().all()
    by_type: dict[str, int] = {}
    for request in pending:
        key = getattr(request.approval_type, "value", request.approval_type)
        by_type[str(key)] = by_type.get(str(key), 0) + 1
    oldest = min((r.created_at for r in pending if r.created_at is not None), default=None)
    decided = db.execute(
        select(func.count())
        .select_from(ApprovalRequest)
        .where(ApprovalRequest.status.in_([ApprovalStatus.APPROVED, ApprovalStatus.REJECTED]))
    ).scalar_one()
    return ApprovalSummaryOut(
        pending=len(pending),
        by_type=by_type,
        oldest_pending_at=oldest,
        decided=int(decided),
    )


def _exception_summary(db: Session) -> ExceptionSummaryOut:
    rows = db.execute(
        select(ExceptionRecord.severity, ExceptionRecord.status, func.count()).group_by(
            ExceptionRecord.severity, ExceptionRecord.status
        )
    ).all()
    by_severity: dict[str, int] = {}
    by_status: dict[str, int] = {}
    total = 0
    for severity, status, count in rows:
        total += int(count)
        by_severity[str(severity or "unspecified")] = by_severity.get(str(severity or "unspecified"), 0) + int(count)
        by_status[str(status or "unspecified")] = by_status.get(str(status or "unspecified"), 0) + int(count)
    resolved = by_status.get("resolved", 0)
    return ExceptionSummaryOut(
        total=total, unresolved=total - resolved, by_severity=by_severity, by_status=by_status
    )


def _cost_summary(db: Session) -> CostSummaryOut:
    now = datetime.now(timezone.utc)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week = now - timedelta(days=7)
    month = today.replace(day=1)

    def _sum(since: datetime) -> tuple[Decimal, str | None]:
        rows = db.execute(
            select(CostRecord.currency, func.coalesce(func.sum(CostRecord.amount), 0))
            .where(CostRecord.recorded_at >= since)
            .group_by(CostRecord.currency)
        ).all()
        if not rows:
            return Decimal("0"), None
        if len(rows) == 1:
            return Decimal(str(rows[0][1])), rows[0][0]
        # Mixed currencies are never added together; the list below carries each.
        return Decimal("0"), None

    def _by_currency(since: datetime) -> dict[str, str]:
        rows = db.execute(
            select(CostRecord.currency, func.coalesce(func.sum(CostRecord.amount), 0))
            .where(CostRecord.recorded_at >= since)
            .group_by(CostRecord.currency)
        ).all()
        return {str(currency or "unspecified"): str(amount) for currency, amount in rows}

    tokens = db.execute(
        select(
            func.coalesce(func.sum(UsageRecord.input_tokens), 0),
            func.coalesce(func.sum(UsageRecord.output_tokens), 0),
        ).where(UsageRecord.recorded_at >= month)
    ).one()
    runs = db.execute(
        select(func.count()).select_from(AgentRun).where(AgentRun.started_at >= today)
    ).scalar_one()
    today_amount, today_currency = _sum(today)
    return CostSummaryOut(
        currency=today_currency,
        today=today_amount,
        last_7_days=_sum(week)[0],
        this_month=_sum(month)[0],
        by_currency_this_month=_by_currency(month),
        input_tokens_this_month=int(tokens[0]),
        output_tokens_this_month=int(tokens[1]),
        runs_today=int(runs),
        windows={"today_start": today, "last_7_days_start": week, "month_start": month},
    )


def _system_health(db: Session) -> SystemHealthOut:
    states = kill_switch.states(db)
    engaged = [state.code for state in states if state.engaged]
    return SystemHealthOut(
        database="ok",
        kill_switches_engaged=engaged,
        kill_switch_count=len(states),
    )


@router.get("/company", response_model=CompanyOverviewOut)
def company_overview(
    db: Session = Depends(get_db), principal: Principal = Depends(require("reporting:read"))
) -> CompanyOverviewOut:
    """Screen F-01: the whole company in one payload."""
    _require_corporate(principal)
    organization = db.execute(select(Organization).order_by(Organization.created_at)).scalars().first()
    departments = db.execute(select(func.count()).select_from(Department)).scalar_one()
    instances = db.execute(select(func.count()).select_from(AgentInstance)).scalar_one()
    return CompanyOverviewOut(
        generated_at=datetime.now(timezone.utc),
        organization_name=getattr(organization, "legal_name", None),
        departments=int(departments),
        agents=_status_counts(db, AgentRole, AgentRole.role_status),
        agent_instances=int(instances),
        clients=_status_counts(db, Client, Client.status),
        tasks=_task_summary(db),
        approvals=_approval_summary(db),
        exceptions=_exception_summary(db),
        costs=_cost_summary(db),
        system_health=_system_health(db),
    )


@router.get("/approvals", response_model=ApprovalSummaryOut)
def approvals_dashboard(
    db: Session = Depends(get_db), principal: Principal = Depends(require("reporting:read"))
) -> ApprovalSummaryOut:
    _require_corporate(principal)
    return _approval_summary(db)


@router.get("/exceptions", response_model=ExceptionSummaryOut)
def exceptions_dashboard(
    db: Session = Depends(get_db), principal: Principal = Depends(require("reporting:read"))
) -> ExceptionSummaryOut:
    _require_corporate(principal)
    return _exception_summary(db)


@router.get("/costs", response_model=CostSummaryOut)
def costs_dashboard(
    db: Session = Depends(get_db), principal: Principal = Depends(require("reporting:read"))
) -> CostSummaryOut:
    _require_corporate(principal)
    return _cost_summary(db)


@router.get("/agents", response_model=AgentPerformanceOut)
def agents_dashboard(
    db: Session = Depends(get_db), principal: Principal = Depends(require("reporting:read"))
) -> AgentPerformanceOut:
    """Screen F-09: how the Agent workforce is actually doing."""
    _require_corporate(principal)
    now = datetime.now(timezone.utc)
    day = now - timedelta(days=1)
    week = now - timedelta(days=7)
    by_status = db.execute(
        select(AgentRun.execution_status, func.count()).group_by(AgentRun.execution_status)
    ).all()
    last_day = db.execute(
        select(func.count()).select_from(AgentRun).where(AgentRun.started_at >= day)
    ).scalar_one()
    last_week = db.execute(
        select(func.count()).select_from(AgentRun).where(AgentRun.started_at >= week)
    ).scalar_one()
    failures_week = db.execute(
        select(func.count())
        .select_from(AgentRun)
        .where(AgentRun.started_at >= week, AgentRun.execution_status.in_(["failed", "error"]))
    ).scalar_one()
    return AgentPerformanceOut(
        generated_at=now,
        roles=_status_counts(db, AgentRole, AgentRole.role_status),
        runs_by_status={str(status or "unspecified"): int(count) for status, count in by_status},
        runs_last_24h=int(last_day),
        runs_last_7_days=int(last_week),
        failures_last_7_days=int(failures_week),
    )


@router.get("/system-health", response_model=SystemHealthOut)
def system_health_dashboard(
    db: Session = Depends(get_db), principal: Principal = Depends(require("reporting:read"))
) -> SystemHealthOut:
    _require_corporate(principal)
    return _system_health(db)
