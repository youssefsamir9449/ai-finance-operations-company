"""Idempotency keys for operations that create or trigger work (TIS-001 Part 7.4).

A caller sends ``Idempotency-Key``. The first request runs and its final
response is stored; a repeat with the same key and the same payload returns the
stored response instead of creating a second record. A repeat with the same key
but a different payload is refused with 409.
"""
from __future__ import annotations

import hashlib
import json

from fastapi import Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy import Integer, String, UniqueConstraint, select
from sqlalchemy.dialects.postgresql import JSONB
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin, get_engine, session_factory
from app.core.envelope import error_envelope
from sqlalchemy.orm import Mapped, mapped_column

IDEMPOTENT_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class IdempotencyKey(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "idempotency_keys"
    __table_args__ = (
        UniqueConstraint("key", "endpoint", "actor_id", name="uq_idempotency_key"),
    )

    key: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    endpoint: Mapped[str] = mapped_column(String(200), nullable=False)
    # A hash of the caller's credentials: two callers may use the same key text.
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response_body: Mapped[dict | None] = mapped_column(JSONB)


class IdempotencyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        key = request.headers.get("Idempotency-Key")
        if not key or request.method not in IDEMPOTENT_METHODS:
            return await call_next(request)

        endpoint = f"{request.method} {request.url.path}"
        actor = hashlib.sha256(
            request.headers.get("authorization", "").encode("utf-8")
        ).hexdigest()[:32]
        body = await request.body()
        request_hash = hashlib.sha256(body).hexdigest()

        try:
            with session_factory(get_engine())() as session:
                stored = session.execute(
                    select(IdempotencyKey).where(
                        IdempotencyKey.key == key,
                        IdempotencyKey.endpoint == endpoint,
                        IdempotencyKey.actor_id == actor,
                    )
                ).scalar_one_or_none()
                if stored is not None:
                    if stored.request_hash != request_hash:
                        return JSONResponse(
                            status_code=409,
                            content=error_envelope(
                                request,
                                "IDEMPOTENCY_KEY_REUSED",
                                "This Idempotency-Key was already used with a different payload.",
                            ),
                        )
                    return JSONResponse(
                        status_code=stored.status_code, content=stored.response_body or {}
                    )
        except Exception:  # the store must never block the request itself
            pass

        response = await call_next(request)

        raw = b"".join([chunk async for chunk in response.body_iterator])
        if 200 <= response.status_code < 300:
            try:
                payload = json.loads(raw) if raw else None
            except ValueError:
                payload = None
            try:
                with session_factory(get_engine())() as session:
                    session.add(
                        IdempotencyKey(
                            key=key,
                            endpoint=endpoint,
                            actor_id=actor,
                            request_hash=request_hash,
                            status_code=response.status_code,
                            response_body=payload,
                        )
                    )
                    session.commit()
            except Exception:
                pass

        headers = {
            k: v for k, v in response.headers.items() if k.lower() != "content-length"
        }
        return Response(
            content=raw,
            status_code=response.status_code,
            headers=headers,
            media_type=response.headers.get("content-type"),
        )
