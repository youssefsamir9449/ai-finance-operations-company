"""Import every ORM model so ``Base.metadata`` is complete.

Alembic's env and the test harness import this module once; SQLAlchemy then
knows every table, whether or not the import order of the modules is stable.

"Every" is the point, and it had stopped being true: the session, budget,
support and security models were added after this list was written, so their
five tables existed in the migrations and in the running application but not in
the metadata. Autogenerate reads the metadata, so it would have proposed
dropping them. ``scripts/schema_drift.py`` now compares the two and fails on a
table the migrations create that no model declares.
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
from app.modules.sessions import models as session_models  # noqa: F401
from app.modules.budgets import models as budget_models  # noqa: F401
from app.modules.support import models as support_models  # noqa: F401
from app.modules.security import models as security_models  # noqa: F401
