"""Background worker entry point (TIS-001 Parts 12.2, 12.3).

Two jobs, in this order, on every pass:

1. Publish: hand pending outbox rows to the queue and record the delivery.
2. Consume: process what the queue delivered, idempotently.

PostgreSQL holds the durable state; the queue only carries wake-ups. That is why
the worker can be started at any moment and why a stopped worker loses nothing:
the next pass publishes whatever is still pending.

Run it with::

    python -m app.workflow_engine.worker --once      # one pass, then exit
    python -m app.workflow_engine.worker --loop      # keep going

Redis and Celery are the documented production transport (Part 12.2). Neither is
installed in this environment, so what runs here is the in-process queue: the
same publisher and the same consumer, with delivery happening in the same
process. Nothing in this file claims to have run against Redis.
"""
from __future__ import annotations

import argparse
import logging
import time

import app.shared.models  # noqa: F401  the full registry: a process of its own must know every table
from app.core.database import apply_scope, get_admin_engine, session_factory
from app.workflow_engine import consumer, engine, publisher
from app.workflow_engine.queue import get_queue

logger = logging.getLogger(__name__)


def run_once(*, worker_id: str = "worker-1", limit: int = 50) -> dict:
    """One publish pass and one consume pass. Returns what happened."""
    factory = session_factory(get_admin_engine())
    queue = get_queue()

    with factory() as session:
        # The outbox and the workflow tables are corporate state: background
        # processing runs with corporate scope, exactly as seeding does.
        apply_scope(session, None, True)
        published = publisher.publish_pending(session, limit=limit)
        session.commit()

    delivered = list(getattr(queue, "published", []))
    counts = {"processed": 0, "duplicates": 0, "ignored": 0, "failed": 0}
    for _topic, message in delivered:
        # One session per event. The scope is set per transaction, so a session
        # that has already committed would silently see nothing afterwards.
        with factory() as session:
            apply_scope(session, None, True)
            try:
                outcome = consumer.handle_event(session, message, worker_id=worker_id)
            except Exception:  # one bad event must not stop the pass
                logger.exception("event %s failed", message.get("event_id"))
                counts["failed"] += 1
                continue
        counts[outcome] = counts.get(outcome, 0) + 1

    retried = 0
    with factory() as session:
        apply_scope(session, None, True)
        due = engine.due_retries(session)
    for run_id in due:
        with factory() as session:
            apply_scope(session, None, True)
            try:
                engine.advance(session, run_id, worker_id=worker_id)
                session.commit()
            except Exception:
                logger.exception("retry of run %s failed", run_id)
                counts["failed"] += 1
                continue
        retried += 1

    return {"published": published, "retried": retried, **counts}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI-COS background worker")
    parser.add_argument("--once", action="store_true", help="run one pass and exit")
    parser.add_argument("--loop", action="store_true", help="keep running")
    parser.add_argument("--interval", type=float, default=2.0, help="seconds between passes")
    parser.add_argument("--worker-id", default="worker-1")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    if not args.loop:
        result = run_once(worker_id=args.worker_id)
        print(
            "published {published}, retried {retried}, processed {processed}, "
            "duplicates {duplicates}, ignored {ignored}, failed {failed}".format(**result)
        )
        return 0

    logger.info("worker %s starting", args.worker_id)
    try:
        while True:
            result = run_once(worker_id=args.worker_id)
            if any(result.values()):
                logger.info("pass: %s", result)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        logger.info("worker %s stopped", args.worker_id)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
