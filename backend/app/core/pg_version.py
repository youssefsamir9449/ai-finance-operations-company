"""PostgreSQL version guard (Founder decision, 2026-12-09).

The platform is pinned to PostgreSQL 19. The guard reads ``SELECT version()``
from the live server and refuses to continue unless the major version is 19.

It runs in two places: before Alembic applies any migration, and when the API
process starts. Both read the server itself rather than a configured string, so
a connection to the wrong instance is caught.

The override exists for a local development database only. It is refused in
staging and production by ``Settings.assert_runtime_safe``, which raises before
this module is ever reached there, and it is checked again here so a caller
cannot enable it by bypassing the startup check.
"""
from __future__ import annotations

import re

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.core.config import settings

REQUIRED_MAJOR = 19


class DatabaseVersionError(RuntimeError):
    """The connected server is not the pinned PostgreSQL major version."""


def server_version(engine: Engine) -> str:
    with engine.connect() as connection:
        return str(connection.execute(text("SELECT version()")).scalar_one())


def major_version(version_string: str) -> int:
    match = re.search(r"PostgreSQL\s+(\d+)", version_string)
    if not match:
        raise DatabaseVersionError(f"cannot read a PostgreSQL version from {version_string!r}")
    return int(match.group(1))


def assert_postgres_19(engine: Engine) -> str:
    """Return the server version string, or raise ``DatabaseVersionError``."""
    if not settings.require_postgres_19:
        # Only reachable in development: the startup guard refuses this setting
        # in staging and production.
        if not settings.is_development:
            raise DatabaseVersionError(
                "REQUIRE_POSTGRES_19 cannot be disabled outside development"
            )
        return server_version(engine)

    version_string = server_version(engine)
    major = major_version(version_string)
    if major == REQUIRED_MAJOR:
        return version_string
    if settings.allow_postgres_version_mismatch:
        if not settings.is_development:
            raise DatabaseVersionError(
                "ALLOW_POSTGRES_VERSION_MISMATCH cannot be enabled outside development"
            )
        return version_string
    raise DatabaseVersionError(
        f"PostgreSQL {REQUIRED_MAJOR} is required but the server reports {version_string!r}. "
        "Migrations were not applied. Set ALLOW_POSTGRES_VERSION_MISMATCH=true only for a "
        "local development database."
    )
