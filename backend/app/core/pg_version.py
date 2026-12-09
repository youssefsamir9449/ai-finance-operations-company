"""PostgreSQL version reporting (Founder decision 2026-12-09).

The target is PostgreSQL 19. The honest statement of where this project stands is
**tested and deployed on 16, targeted at 19, unverified on 19**, and that is what
this module says out loud at startup instead of pretending otherwise.

It used to be a hard gate that refused to run on anything but 19, with an
environment variable to get past it. Every environment that ever ran this code
set that variable, so the gate only taught people to set it. It is now a loud
line naming the server's actual version and the target, and nothing more: the
reader of the logs learns the truth, and nothing pretends a version has been
verified when it has not.

Running on 19 stays an open item until there is an environment to run it in.
Closing it means provisioning a 19 server, running the full suite against it,
running the migration chain up and back down there, and only then changing the
word "unverified".
"""
from __future__ import annotations

import logging
import re

from sqlalchemy import text
from sqlalchemy.engine import Engine

logger = logging.getLogger("acos.pg_version")

#: The version the platform targets. Not a claim that it has been verified.
TARGET_MAJOR = 19


class DatabaseVersionError(RuntimeError):
    """The server's version string could not be read."""


def server_version(engine: Engine) -> str:
    with engine.connect() as connection:
        return str(connection.execute(text("SELECT version()")).scalar_one())


def major_version(version_string: str) -> int:
    match = re.search(r"PostgreSQL\s+(\d+)", version_string)
    if not match:
        raise DatabaseVersionError(f"cannot read a PostgreSQL version from {version_string!r}")
    return int(match.group(1))


def version_report(version_string: str) -> str:
    """The line this deployment prints about its server. Never a permission."""
    major = major_version(version_string)
    if major == TARGET_MAJOR:
        return f"postgresql version: {major} (matches the target {TARGET_MAJOR})"
    return (
        f"postgresql version: {major}; target: {TARGET_MAJOR}; this server is not the target "
        "version, and the target has not been verified anywhere yet"
    )


def report_postgres_version(engine: Engine) -> str:
    """Log the server's actual version against the target, and return it.

    Never raises on a version mismatch: a version is a fact to report, not a
    permission to grant. An unreadable version string is logged as unknown rather
    than crashing a process that is otherwise healthy.
    """
    try:
        version_string = server_version(engine)
        major = major_version(version_string)
    except Exception as error:  # noqa: BLE001 - reporting must not take the process down
        logger.warning("postgresql version: unknown (%s); target: %s", error, TARGET_MAJOR)
        return "unknown"

    line = version_report(version_string)
    if major == TARGET_MAJOR:
        logger.info(line)
    else:
        logger.warning(line)
    return version_string
