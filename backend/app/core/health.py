"""Liveness and database readiness."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "environment": settings.environment,
        "auth_provider": settings.auth_provider,
    }


@router.get("/health/db")
def health_db(db: Session = Depends(get_db)) -> dict:
    version = db.execute(text("SELECT version()")).scalar_one()
    role = db.execute(text("SELECT current_user")).scalar_one()
    row_security = db.execute(
        text("SELECT count(*) FROM pg_tables WHERE schemaname NOT IN ('pg_catalog', 'information_schema', 'pg_toast') AND rowsecurity")
    ).scalar_one()
    return {
        "status": "ok",
        "database": version.split(",")[0],
        "runtime_role": role,
        "tables_with_rls": row_security,
    }
