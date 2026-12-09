"""Emergency kill switch (TIS-001 Part 14.6, Part 18 Scenario 10, Master Blueprint 16.5).

Five independent controls, each held in ``security.system_controls`` so the
Founder can engage it while the agent orchestration layer is broken, and each
also forced on by an environment variable so infrastructure can hold a control
engaged even if the application or its database is compromised.

The database row is the control of record. The environment variable can only
engage a control, never release one: releasing is a Founder action recorded with
an audit event.
"""
from __future__ import annotations

import enum
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import KillSwitchEngaged, NotFound
from app.modules.audit import service as audit


class Control(str, enum.Enum):
    """The five controls TIS-001 Part 14.6 names."""

    GLOBAL_EXTERNAL_ACTIONS_DISABLED = "GLOBAL_EXTERNAL_ACTIONS_DISABLED"
    FINANCIAL_POSTING_DISABLED = "FINANCIAL_POSTING_DISABLED"
    CLIENT_OPERATIONS_PAUSED = "CLIENT_OPERATIONS_PAUSED"
    AGENT_RUNTIME_PAUSED = "AGENT_RUNTIME_PAUSED"
    INTEGRATIONS_DISABLED = "INTEGRATIONS_DISABLED"


ENVIRONMENT_FLAGS: dict[Control, str] = {
    Control.GLOBAL_EXTERNAL_ACTIONS_DISABLED: "kill_switch_global_external_actions_disabled",
    Control.FINANCIAL_POSTING_DISABLED: "kill_switch_financial_posting_disabled",
    Control.CLIENT_OPERATIONS_PAUSED: "kill_switch_client_operations_paused",
    Control.AGENT_RUNTIME_PAUSED: "kill_switch_agent_runtime_paused",
    Control.INTEGRATIONS_DISABLED: "kill_switch_integrations_disabled",
}


@dataclass(frozen=True)
class ControlState:
    code: str
    engaged: bool
    source: str  # "database" | "environment" | "database+environment"
    reason: str | None = None
    engaged_by: uuid.UUID | None = None
    engaged_at: datetime | None = None


def _model():
    from app.modules.security.models import SystemControl

    return SystemControl


def _row(db: Session, control: Control):
    return db.get(_model(), control.value)


def _environment_engaged(control: Control) -> bool:
    return bool(getattr(settings, ENVIRONMENT_FLAGS[control], False))


def state(db: Session, control: Control) -> ControlState:
    row = _row(db, control)
    from_database = bool(row is not None and row.engaged)
    from_environment = _environment_engaged(control)
    if from_database and from_environment:
        source = "database+environment"
    elif from_environment:
        source = "environment"
    else:
        source = "database"
    return ControlState(
        code=control.value,
        engaged=from_database or from_environment,
        source=source,
        reason=(row.reason if row is not None else None),
        engaged_by=(row.engaged_by if row is not None else None),
        engaged_at=(row.engaged_at if row is not None else None),
    )


def states(db: Session) -> list[ControlState]:
    return [state(db, control) for control in Control]


def is_engaged(db: Session, control: Control) -> bool:
    return state(db, control).engaged


def assert_clear(db: Session, control: Control) -> None:
    """Refuse the work when the control is engaged."""
    current = state(db, control)
    if current.engaged:
        raise KillSwitchEngaged(
            f"{control.value} is engaged; the operation is suspended",
            details={"control": control.value, "source": current.source, "reason": current.reason},
        )


def engage(
    db: Session,
    control: Control,
    *,
    user_id: uuid.UUID | None,
    reason: str | None = None,
) -> ControlState:
    row = _row(db, control)
    if row is None:
        raise NotFound("unknown kill switch control")
    now = datetime.now(timezone.utc)
    row.engaged = True
    row.reason = reason
    row.engaged_by = user_id
    row.engaged_at = now
    row.updated_at = now
    db.flush()
    audit.record(
        db,
        event_type="security.kill_switch.engaged",
        entity_type="system_control",
        entity_id=control.value,
        actor_user_id=user_id,
        summary=f"{control.value} engaged",
        payload={"control": control.value, "reason": reason},
    )
    return state(db, control)


def release(
    db: Session,
    control: Control,
    *,
    user_id: uuid.UUID | None,
    reason: str | None = None,
) -> ControlState:
    row = _row(db, control)
    if row is None:
        raise NotFound("unknown kill switch control")
    now = datetime.now(timezone.utc)
    row.engaged = False
    row.reason = reason
    row.released_by = user_id
    row.released_at = now
    row.updated_at = now
    db.flush()
    audit.record(
        db,
        event_type="security.kill_switch.released",
        entity_type="system_control",
        entity_id=control.value,
        actor_user_id=user_id,
        summary=f"{control.value} released",
        payload={"control": control.value, "reason": reason},
    )
    return state(db, control)


def control_for_code(code: str) -> Control:
    try:
        return Control(code)
    except ValueError as error:
        raise NotFound(f"no such kill switch control: {code}") from error
