"""AI-COS backend API.

Phase 1 Foundation (ACOS-001 Part 18): authentication, organization registry,
agent registry, department registry, client registry, database foundation and
permission management.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import api_router
from app.core.config import settings
from app.core.exceptions import DomainError


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.assert_runtime_safe()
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

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "message": exc.message, "details": exc.details},
    )


@app.get("/", include_in_schema=False)
def root() -> dict:
    return {
        "service": "AI-COS API",
        "phase": "Phase 1 Foundation",
        "docs": "/docs",
        "api": settings.api_prefix,
    }


app.include_router(api_router, prefix=settings.api_prefix)
