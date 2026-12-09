"""Database foundation: declarative base, engine/session lifecycle and tenant context.

TIS-001 Part 3.1 lists this as ``app/core/database.py``; the three former modules
(``db/base``, ``db/session``, ``db/tenancy``) are merged here unchanged.
"""

from __future__ import annotations


# ----------------------------------------------------------------------
# from db/base.py
# ----------------------------------------------------------------------


import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def enum_column(py_enum: type[enum.Enum], name: str):
    return SAEnum(
        py_enum,
        native_enum=False,
        length=48,
        name=name,
        values_callable=lambda members: [member.value for member in members],
        validate_strings=True,
    )


class Base(DeclarativeBase):
    pass


class UUIDPrimaryKeyMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )


class OptionalTenantMixin:
    """Tenant reference for rows that may also be corporate (tenant NULL).

    Task and workflow rows belong to a client when they are client work, and to
    the agency itself when they are internal (TIS-001 Part 4.3 D/E do not
    require a client for internal tasks).
    """

    tenant_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("clients.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )


class TenantScopedMixin:

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("clients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


# ----------------------------------------------------------------------
# from db/session.py
# ----------------------------------------------------------------------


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


# ----------------------------------------------------------------------
# from db/tenancy.py
# ----------------------------------------------------------------------


import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session

TENANT_SETTING = "app.tenant_id"
CORPORATE_SETTING = "app.corporate_scope"


def apply_scope(
    session: Session, tenant_id: uuid.UUID | None, corporate_scope: bool
) -> None:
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
