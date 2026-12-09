"""Outbox publisher (TIS-001 Part 12.3 steps 3-6).

Reads pending rows with ``FOR UPDATE SKIP LOCKED`` so several publishers can run
at once, hands each to the queue, and records the delivery status. A row that
fails is retried on the next pass with a bounded backoff.
"""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import utcnow
from app.workflow_engine.outbox import OutboxEvent, OutboxStatus
from app.workflow_engine.queue import get_queue

MAX_ATTEMPTS = 5
TOPIC = "acos.events"


def publish_pending(db: Session, *, limit: int = 50) -> int:
    moment = utcnow()
    rows = list(
        db.execute(
            select(OutboxEvent)
            .where(
                OutboxEvent.status == OutboxStatus.PENDING,
                (OutboxEvent.available_at.is_(None)) | (OutboxEvent.available_at <= moment),
            )
            .order_by(OutboxEvent.created_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        ).scalars()
    )
    queue = get_queue()
    published = 0
    for row in rows:
        row.attempt_count += 1
        try:
            queue.publish(
                TOPIC,
                {
                    "event_id": str(row.id),
                    "event_type": row.event_type,
                    "aggregate_type": row.aggregate_type,
                    "aggregate_id": str(row.aggregate_id),
                    "payload": row.event_payload,
                },
            )
        except Exception as error:  # queue unavailable: keep the row pending
            row.last_error = str(error)
            if row.attempt_count >= MAX_ATTEMPTS:
                row.status = OutboxStatus.FAILED
            else:
                row.available_at = moment + timedelta(seconds=2**row.attempt_count)
            continue
        row.status = OutboxStatus.PUBLISHED
        row.published_at = moment
        row.last_error = None
        published += 1
    db.flush()
    return published
