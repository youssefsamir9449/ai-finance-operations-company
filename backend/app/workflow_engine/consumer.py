"""Event consumer (TIS-001 Part 12.3 step 6, Part 12.5).

The publisher hands events to the queue; this is what picks them up. Three rules
shape it:

* Idempotent. A queue may deliver the same message twice, and a publisher that
  failed after publishing will publish again. Each event id is claimed once in
  ``ops.consumed_events``, so a second delivery does nothing.
* The workflow engine stays in charge. A consumer never decides what happens
  next; it works out which run an event concerns and asks the engine to advance
  it. The engine's own step state and lease decide whether anything moves.
* An event that concerns no run is recorded as ignored, not dropped. The ledger
  says what was seen and what was done with it, which is what makes a quiet
  consumer auditable.
"""
from __future__ import annotations

import logging
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import utcnow
from app.modules.workflows.models import WorkflowRun
from app.workflow_engine import engine
from app.workflow_engine.outbox import ConsumedEvent
from app.workflow_engine.queue import JobQueue

logger = logging.getLogger(__name__)

HANDLER = "workflow_engine.consumer"
RUN_AGGREGATES = {"workflow_run", "workflowrun"}
STEP_AGGREGATES = {"workflow_step", "workflowstep"}


def _run_id_for(db: Session, message: dict) -> uuid.UUID | None:
    """Which workflow run, if any, this event concerns.

    The aggregate id is not always the run id: a step event carries a step id and
    names its run in the payload.
    """
    aggregate_type = str(message.get("aggregate_type") or "")
    aggregate_id = message.get("aggregate_id")
    payload = message.get("payload") or {}
    if not aggregate_id:
        return None

    if aggregate_type in RUN_AGGREGATES:
        return uuid.UUID(str(aggregate_id))

    if aggregate_type in STEP_AGGREGATES:
        run_id = payload.get("run_id")
        return uuid.UUID(str(run_id)) if run_id else None

    return None


def _claim(db: Session, message: dict, outcome: str) -> bool:
    """Claim the event id. False means somebody already claimed it."""
    try:
        # A savepoint, so a losing claim rolls back only the claim and not the
        # caller's transaction or the work already done on this session.
        with db.begin_nested():
            db.add(
                ConsumedEvent(
                    event_id=uuid.UUID(str(message["event_id"])),
                    event_type=str(message.get("event_type") or ""),
                    aggregate_type=str(message.get("aggregate_type") or ""),
                    aggregate_id=uuid.UUID(str(message["aggregate_id"]))
                    if message.get("aggregate_id")
                    else None,
                    handler=HANDLER,
                    outcome=outcome,
                    consumed_at=utcnow(),
                )
            )
    except IntegrityError:
        return False
    return True


def handle_event(db: Session, message: dict, *, worker_id: str = "worker-inline") -> str:
    """Process one queue message. Returns processed, duplicate or ignored."""
    event_id = message.get("event_id")
    if not event_id:
        return "ignored"

    run_id = _run_id_for(db, message)
    # A run cannot disappear: ops.workflow_runs is referenced by RESTRICT from
    # everything downstream. If the id does not resolve, there is nothing to
    # advance, and the ledger records that rather than raising into the queue.
    run = db.get(WorkflowRun, run_id) if run_id is not None else None
    if run is None:
        if run_id is not None:
            logger.warning("event %s names run %s, which does not exist", event_id, run_id)
        if not _claim(db, message, "ignored"):
            return "duplicate"
        db.commit()
        return "ignored"

    if not _claim(db, message, "processed"):
        return "duplicate"

    run = engine.advance(db, run.id, worker_id=worker_id)
    db.commit()
    logger.info("event %s advanced run %s to %s", event_id, run.id, run.status)
    return "processed"


def register(queue: JobQueue, topic: str, *, worker_id: str = "worker-inline", session_factory) -> None:
    """Attach the consumer to a queue that delivers in-process."""

    def _handler(message: dict) -> None:
        with session_factory() as session:
            handle_event(session, message, worker_id=worker_id)

    subscribe = getattr(queue, "subscribe", None)
    if subscribe is not None:
        subscribe(topic, _handler)


def unconsumed(db: Session, limit: int = 50) -> list[ConsumedEvent]:
    """The most recent claims, newest first."""
    return list(
        db.execute(
            select(ConsumedEvent).order_by(ConsumedEvent.consumed_at.desc()).limit(limit)
        ).scalars()
    )
