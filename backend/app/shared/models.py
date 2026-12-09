"""Import every ORM model so ``Base.metadata`` is complete.

Alembic's env and the test harness import this module once; SQLAlchemy then
knows every table, whether or not the import order of the modules is stable.
"""
from app.modules.identity import models as identity_models  # noqa: F401
from app.modules.organization import models as organization_models  # noqa: F401
from app.modules.agents import models as agent_models  # noqa: F401
from app.modules.clients import models as client_models  # noqa: F401
from app.modules.engagements import models as engagement_models  # noqa: F401
from app.modules.approvals import models as approval_models  # noqa: F401
from app.modules.audit import models as audit_models  # noqa: F401
from app.modules.tasks import models as task_models  # noqa: F401
from app.modules.workflows import models as workflow_models  # noqa: F401
from app.modules.documents import models as document_models  # noqa: F401
from app.modules.finance import models as finance_models  # noqa: F401
from app.workflow_engine.outbox import ConsumedEvent, OutboxEvent  # noqa: F401
from app.core.idempotency import IdempotencyKey  # noqa: F401
from app.agent_runtime import models as runtime_models  # noqa: F401
from app.modules.exceptions import models as exception_models  # noqa: F401
