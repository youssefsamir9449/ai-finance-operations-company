"""Engine and session factories.

Two engines by design (ACOS-001 Part 7.3: "Database migrations must be
separated from runtime credentials"):

* ``get_engine()``       runtime role, subject to row level security.
* ``get_admin_engine()`` owner role, used only by Alembic and the seeder.
"""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

_runtime_engine: Engine | None = None
_admin_engine: Engine | None = None


def get_engine() -> Engine:
    global _runtime_engine
    if _runtime_engine is None:
        if not settings.database_url:
            raise RuntimeError("DATABASE_URL is not set; copy api/.env.example to api/.env")
        _runtime_engine = create_engine(settings.database_url, pool_pre_ping=True, future=True)
    return _runtime_engine


def get_admin_engine() -> Engine:
    global _admin_engine
    if _admin_engine is None:
        url = settings.database_admin_url or settings.database_url
        if not url:
            raise RuntimeError(
                "DATABASE_ADMIN_URL is not set; migrations and seeding need the owner role"
            )
        _admin_engine = create_engine(url, pool_pre_ping=True, future=True)
    return _admin_engine


def session_factory(engine: Engine | None = None) -> sessionmaker[Session]:
    return sessionmaker(bind=engine or get_engine(), expire_on_commit=False, future=True)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one runtime session per request."""
    session = session_factory()()
    try:
        yield session
        # One transaction per request: commit on success, roll back on failure.
        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()


def dispose_engines() -> None:
    global _runtime_engine, _admin_engine
    for engine in (_runtime_engine, _admin_engine):
        if engine is not None:
            engine.dispose()
    _runtime_engine = None
    _admin_engine = None
