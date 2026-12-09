"""Background job queue (TIS-001 Part 12.2).

PostgreSQL holds the durable state; the queue only carries wake-ups. Redis is
used when ``REDIS_URL`` is configured, otherwise the queue runs in-process so the
same code path is exercised in development and tests. PostgreSQL is never only a
cache: a lost queue message is recovered by the outbox publisher, which keeps
retrying rows that were never marked published.
"""
from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Protocol

from app.core.config import settings

logger = logging.getLogger(__name__)


class JobQueue(Protocol):
    def publish(self, topic: str, message: dict) -> None: ...


class InlineQueue:
    """Delivers immediately to the registered handlers."""

    def __init__(self) -> None:
        self.handlers: dict[str, Callable[[dict], None]] = {}
        self.published: list[tuple[str, dict]] = []

    def subscribe(self, topic: str, handler: Callable[[dict], None]) -> None:
        self.handlers[topic] = handler

    def publish(self, topic: str, message: dict) -> None:
        self.published.append((topic, message))
        handler = self.handlers.get(topic)
        if handler is not None:
            handler(message)


class RedisQueue:
    """Publishes to a Redis list; workers block on it with BRPOP."""

    def __init__(self, url: str) -> None:
        import redis  # imported lazily so Redis stays optional

        self.client = redis.Redis.from_url(url)

    def publish(self, topic: str, message: dict) -> None:
        self.client.rpush(topic, json.dumps(message))


_queue: JobQueue | None = None


def get_queue() -> JobQueue:
    global _queue
    if _queue is None:
        if settings.redis_url:
            try:
                _queue = RedisQueue(settings.redis_url)
            except Exception:  # pragma: no cover - only when redis is unreachable
                logger.warning("redis unavailable, falling back to the inline queue")
                _queue = InlineQueue()
        else:
            _queue = InlineQueue()
    return _queue


def set_queue(queue: JobQueue | None) -> None:
    """Test seam."""
    global _queue
    _queue = queue
