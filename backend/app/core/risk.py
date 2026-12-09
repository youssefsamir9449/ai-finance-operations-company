"""Risk levels: a missing or unfamiliar level is never read as low risk.

DBI-001 states ``security.permission_catalog.risk_level`` NOT NULL. No source in
the pack states what the level of any of the forty permissions is, and no model
maps the column, so every row holds null. Founder decision 2026-12-09: the levels
are not to be invented, because the value gates approvals and an invented level
would let a real action through unreviewed. The gap is recorded as a dated
deviation in the Phase 1 document instead.

What the code must do in the meantime is refuse to treat a missing or unfamiliar
level as permissive. This module is the only place that turns a stored value into
a risk, so there is one answer rather than one per caller. When the levels are
stated, they go in ``KNOWN_LEVELS``; until then nothing is known, so everything
is treated as the most restrictive thing there is, an unclassified risk.
"""
from __future__ import annotations

RESTRICTIVE_UNKNOWN = "unclassified"

# Empty on purpose. Add a level here only when a document or the founder states
# it; adding one is what makes it eligible to be treated as anything but unknown.
KNOWN_LEVELS: frozenset[str] = frozenset()


def effective_risk_level(value: str | None) -> str:
    """The level to act on, which for anything unknown is the restrictive one."""
    normalized = (value or "").strip().lower()
    return normalized if normalized in KNOWN_LEVELS else RESTRICTIVE_UNKNOWN


def is_treated_as_restrictive(value: str | None) -> bool:
    """True unless the level is one this system has been told about."""
    return effective_risk_level(value) == RESTRICTIVE_UNKNOWN
