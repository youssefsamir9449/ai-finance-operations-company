"""API v1 router aggregation (TIS-001 Part 6 API groups)."""
from fastapi import APIRouter

from app.core import health
from app.modules.agents import router as agents
from app.modules.approvals import router as approvals
from app.modules.budgets import router as budgets
from app.modules.clients import router as clients
from app.modules.dashboard import router as dashboard
from app.modules.documents import router as documents
from app.modules.exceptions import router as exceptions
from app.modules.finance import router as finance
from app.modules.integrations import router as integrations
from app.modules.identity import router as auth
from app.modules.organization import router as organization
from app.modules.permissions import router as permissions
from app.modules.reporting import router as reporting
from app.modules.sessions import router as sessions
from app.modules.support import router as support
from app.modules.security import router as security
from app.modules.tasks import router as tasks
from app.modules.tasks import run_router
from app.modules.workflows import router as workflows

api_router = APIRouter()

for _module in (
    health,
    auth,
    organization,
    agents,
    clients,
    permissions,
    security,
    approvals,
    budgets,
    tasks,
    workflows,
    documents,
    finance,
    integrations,
    reporting,
    support,
    sessions,
    exceptions,
    dashboard,
    run_router,
):
    api_router.include_router(_module.router)

__all__ = ["api_router"]
