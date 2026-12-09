"""An unknown risk level is never read as a safe one.

DBI-001 says permission_catalog.risk_level is NOT NULL. No source states the level
of any permission, so the column stays nullable and the deviation is recorded in
the Phase 1 document (Founder decision 2026-12-09: do not invent the levels,
because the value gates approvals). These tests hold the two halves of that
decision: nothing treats a missing level as permissive, and the day levels exist
the NOT NULL cannot be forgotten.
"""
from __future__ import annotations

from sqlalchemy import text

from app.core.database import apply_scope
from app.core.risk import RESTRICTIVE_UNKNOWN, effective_risk_level, is_treated_as_restrictive


def test_a_missing_or_unfamiliar_level_is_treated_as_the_restrictive_one():
    for value in (None, "", "   ", "low", "medium", "banana", "LOW"):
        assert effective_risk_level(value) == RESTRICTIVE_UNKNOWN
        assert is_treated_as_restrictive(value) is True


def test_the_permission_api_never_returns_a_null_risk_level(client, founder_headers):
    listed = client.get("/api/v1/permissions", headers=founder_headers)
    assert listed.status_code == 200, listed.text
    items = listed.json()["items"] if isinstance(listed.json(), dict) else listed.json()
    assert items, "the permission catalogue should be seeded"
    assert all(item["risk_level"] for item in items)


def test_a_stored_level_makes_the_not_null_requirement_due(admin_session):
    """The guard the founder asked for: the deviation may not outlive the gap.

    While no permission carries a level, the column has to stay nullable and the
    deviation stands. The moment one does, this fails, because the levels now
    exist and DBI-001's NOT NULL is owed.
    """
    apply_scope(admin_session, None, True)
    populated = admin_session.execute(
        text("SELECT count(*) FROM security.permission_catalog WHERE risk_level IS NOT NULL")
    ).scalar()
    nullable = admin_session.execute(
        text(
            "SELECT is_nullable FROM information_schema.columns "
            "WHERE table_schema = 'security' AND table_name = 'permission_catalog' "
            "AND column_name = 'risk_level'"
        )
    ).scalar()
    if populated:
        assert nullable == "NO", (
            f"{populated} permissions now carry a risk level, so DBI-001's NOT NULL is owed: "
            "drop the dated deviation from the Phase 1 document and set the column NOT NULL"
        )
    else:
        assert nullable == "YES", "no permission carries a level, so the column must stay nullable"
