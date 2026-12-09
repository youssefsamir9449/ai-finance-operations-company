"""Tenant scope plumbing for PostgreSQL row level security.

Every request runs inside a transaction whose ``app.tenant_id`` and
``app.corporate_scope`` settings are set by the server from the authenticated
principal. The values are never read from a client-supplied header
(ACOS-001 Part 7.5: "The server determines which tenant the Agent may access").
"""
from __future__ import annotations

import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session

TENANT_SETTING = "app.tenant_id"
CORPORATE_SETTING = "app.corporate_scope"


def apply_scope(
    session: Session, tenant_id: uuid.UUID | None, corporate_scope: bool
) -> None:
    """Set the session-local scope. Must be called inside a transaction."""
    session.execute(
        text("SELECT set_config(:name, :value, true)"),
        {"name": TENANT_SETTING, "value": str(tenant_id) if tenant_id else ""},
    )
    session.execute(
        text("SELECT set_config(:name, :value, true)"),
        {"name": CORPORATE_SETTING, "value": "on" if corporate_scope else "off"},
    )


def current_scope(session: Session) -> tuple[str, str]:
    row = session.execute(
        text(
            "SELECT coalesce(current_setting(:t, true), ''), "
            "coalesce(current_setting(:c, true), '')"
        ),
        {"t": TENANT_SETTING, "c": CORPORATE_SETTING},
    ).one()
    return row[0], row[1]
