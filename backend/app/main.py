"""AI-COS backend API.

Phase 1 Foundation (ACOS-001 Part 18): authentication, organization registry,
agent registry, department registry, client registry, database foundation and
permission management. Layout follows TIS-001 Part 3.1.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from app.api import api_router
from app.core.config import settings
from app.core.database import get_engine
from app.core.envelope import ResponseEnvelopeMiddleware, install_error_handlers
from app.core.pg_version import report_postgres_version
from app.core.idempotency import IdempotencyMiddleware

# Uvicorn's own logger family is the one it configures with a handler, so the
# preflight records below show up in the same server log as the access lines.
logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.assert_runtime_safe()
    # Founder decision 2026-12-09: the server's version is reported against the
    # target. Tested and deployed on 16, targeted at 19, unverified on 19.
    report_postgres_version(get_engine())
    yield


app = FastAPI(
    title="AI-COS API",
    version="0.1.0",
    description=(
        "AI Company Operating System - Phase 1 Foundation. "
        "Authentication, organization registry, agent registry, department registry, "
        "client registry, database foundation and permission management."
    ),
    lifespan=lifespan,
)

install_error_handlers(app)

# Added innermost first: the envelope wraps handler output, the idempotency
# store records the wrapped body, CORS polices origins, and the preflight
# logger stays outermost so it sees every preflight, allowed or refused.
app.add_middleware(ResponseEnvelopeMiddleware)
app.add_middleware(IdempotencyMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex_value,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)


class PreflightOriginLogMiddleware(BaseHTTPMiddleware):
    """Log the Origin of every CORS preflight (development only).

    The client page calls this API from the hosting platform's origin, which
    the access log does not show. When a preflight is refused the browser
    reports a network error ("The API could not be reached"), so the origin
    is recorded here to narrow CORS_ORIGINS down to the real domain.
    """

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS" and "origin" in request.headers:
            logger.info("preflight %s origin=%s", request.url.path, request.headers["origin"])
        return await call_next(request)


# Added after CORS so it sits outside it and sees every preflight, allowed or not.
app.add_middleware(PreflightOriginLogMiddleware)


app.include_router(api_router, prefix=settings.api_prefix)

# The built founder dashboard, when it exists, is served by the API itself so
# the browser talks to one origin. `npm run build` in frontend/ produces it;
# `dist/` is git-ignored, so a checkout without a build simply has no /app.
_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    app.mount("/app", StaticFiles(directory=_FRONTEND_DIST, html=True), name="frontend")

    @app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
    def root() -> RedirectResponse:
        """Landing on `/` opens the dashboard UI, not raw API JSON."""
        return RedirectResponse(url="/app/", status_code=307)

else:

    @app.get("/", include_in_schema=False)
    def root() -> dict:
        return {
            "service": "AI-COS API",
            "phase": "Phase 1 Foundation",
            "docs": "/docs",
            "api": settings.api_prefix,
            "ui": None,
        }
