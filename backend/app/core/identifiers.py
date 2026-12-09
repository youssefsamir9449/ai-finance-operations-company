"""Identifiers the database allocates, so no two callers can produce the same one.

A task code identifies a task. It is quoted in audit entries, in the agent
context and on screen, so two tasks sharing a code is how one task's work gets
read as another's. The code is therefore allocated by a sequence: ``nextval`` is
atomic, two transactions cannot receive the same value, and a unique index on
``ops.tasks.task_code`` refuses a duplicate even if a caller invents its own.
"""
from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session

# ops.tasks.task_code is VARCHAR(64); the number and its separator need 7.
MAX_PREFIX = 57


def next_task_code(db: Session, prefix: str = "TSK") -> str:
    """Allocate the next task code, keeping ``prefix`` for readability."""
    number = int(db.execute(text("SELECT nextval('ops.task_code_seq')")).scalar_one())
    return f"{prefix[:MAX_PREFIX]}-{number:06d}"
