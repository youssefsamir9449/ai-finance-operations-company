"""The one way a cost is recorded (TIS-001 Part 16.2).

Cost attribution is only real if a record cannot exist without its dimensions, so
the recorder refuses a partial one and the database refuses it too. The workflow
is the one dimension that can legitimately be absent: an interactive run belongs
to a task, not to a workflow, and the caller has to say which it is instead of
leaving the field silently empty.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import ValidationFailure
from app.agent_runtime.models import CostRecord

DIMENSIONS = ("client_id", "agent_instance_id", "model_name", "cost_category", "provider")


def record_cost(
    db: Session,
    *,
    client_id: uuid.UUID | None,
    agent_instance_id: uuid.UUID | None,
    model_name: str | None,
    cost_category: str | None,
    provider: str | None,
    amount: Decimal | str | None,
    currency: str | None,
    workflow_run_id: uuid.UUID | None = None,
    interactive: bool = False,
    usage_record_id: uuid.UUID | None = None,
) -> CostRecord:
    missing = [
        name
        for name, value in (
            ("client_id", client_id),
            ("agent_instance_id", agent_instance_id),
            ("model_name", model_name),
            ("cost_category", cost_category),
            ("provider", provider),
            ("amount", amount),
            ("currency", currency),
        )
        if value in (None, "")
    ]
    if missing:
        raise ValidationFailure(
            "a cost record needs every attribution dimension",
            details={"missing": missing},
        )
    if not workflow_run_id and not interactive:
        raise ValidationFailure(
            "a cost record must say whether it belongs to a workflow run or to an interactive run",
            details={"workflow_run_id": None, "interactive": False},
        )
    value = Decimal(str(amount))
    if value < 0:
        raise ValidationFailure(
            "a cost cannot be negative", details={"amount": str(value)}
        )
    record = CostRecord(
        client_id=client_id,
        agent_instance_id=agent_instance_id,
        workflow_run_id=workflow_run_id,
        cost_category=cost_category,
        provider=provider,
        model_name=model_name,
        amount=value,
        currency=currency.upper(),
        usage_record_id=usage_record_id,
        recorded_at=datetime.now(timezone.utc),
    )
    db.add(record)
    db.flush()
    return record
