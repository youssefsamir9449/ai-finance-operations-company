"""Security controls API: the emergency kill switch (TIS-001 Part 14.6).

Engaging or releasing a control is a Founder action and is audited. The
environment can also force a control on; that shows in the ``source`` field and
cannot be cleared from here.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require
from app.core.exceptions import Forbidden
from app.modules.identity.provider import Principal
from app.modules.security.schemas import ControlOut, ControlUpdate
from app.security_engine import kill_switch

router = APIRouter(tags=["security"])


@router.get("/security/controls", response_model=list[ControlOut])
def list_controls(
    db: Session = Depends(get_db), principal: Principal = Depends(require("security:read"))
) -> list[ControlOut]:
    return [ControlOut(**state.__dict__) for state in kill_switch.states(db)]


def _require_founder(principal: Principal) -> None:
    """TIS-001 Part 14.6: the Founder must be able to suspend external actions."""
    if not principal.is_founder:
        raise Forbidden("only the founder may change a kill switch control")


@router.post("/security/controls/{control_code}/engage", response_model=ControlOut)
def engage_control(
    control_code: str,
    payload: ControlUpdate | None = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("security:controlled_write")),
) -> ControlOut:
    _require_founder(principal)
    control = kill_switch.control_for_code(control_code)
    state = kill_switch.engage(
        db, control, user_id=principal.user_id, reason=payload.reason if payload else None
    )
    return ControlOut(**state.__dict__)


@router.post("/security/controls/{control_code}/release", response_model=ControlOut)
def release_control(
    control_code: str,
    payload: ControlUpdate | None = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("security:controlled_write")),
) -> ControlOut:
    _require_founder(principal)
    control = kill_switch.control_for_code(control_code)
    state = kill_switch.release(
        db, control, user_id=principal.user_id, reason=payload.reason if payload else None
    )
    return ControlOut(**state.__dict__)
