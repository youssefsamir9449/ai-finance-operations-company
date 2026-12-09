"""API v1 router aggregation (ACOS-001 Part 11.1 API groups)."""
from fastapi import APIRouter

from app.api.v1 import agents, approvals, auth, clients, health, organizations, permissions

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(organizations.router)
api_router.include_router(agents.router)
api_router.include_router(clients.router)
api_router.include_router(permissions.router)
api_router.include_router(approvals.router)

__all__ = ["api_router"]
