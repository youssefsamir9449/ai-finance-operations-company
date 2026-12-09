"""All ORM models, imported so Alembic sees complete metadata."""
from app.modules.agents.models import (
    AgentInstance,
    AgentPermission,
    AgentPrompt,
    AgentRole,
    AgentStatus,
    AgentToolProfile,
    AgentVersion,
)
from app.modules.approvals.models import (
    ApprovalDecision,
    ApprovalPolicy,
    ApprovalRequest,
    ApprovalStatus,
    DecisionKind,
    ExecutionStatus,
)
from app.modules.audit.models import AccessLog, AuditEvent
from app.modules.clients.models import (
    Client,
    ClientAccountingConfiguration,
    ClientContact,
    ClientEntity,
    ClientReadinessCheck,
    ClientStatus,
    Contract,
    Engagement,
    ReadinessCheckType,
    ReadinessStatus,
    ServicePackage,
    ServiceScope,
)
from app.modules.identity.models import Permission, Role, RolePermission, User, UserRole, UserStatus
from app.modules.organization.models import (
    Department,
    Organization,
    Position,
    RecordStatus,
    RelationshipType,
    ReportingRelationship,
)

__all__ = [
    "AccessLog", "AgentInstance", "AgentPermission", "AgentPrompt", "AgentRole", "AgentStatus",
    "AgentToolProfile", "AgentVersion", "ApprovalDecision", "ApprovalPolicy", "ApprovalRequest",
    "ApprovalStatus", "AuditEvent", "Client", "ClientAccountingConfiguration", "ClientContact",
    "ClientEntity", "ClientReadinessCheck", "ClientStatus", "Contract", "DecisionKind",
    "Department", "Engagement", "ExecutionStatus", "Organization", "Permission", "Position",
    "ReadinessCheckType", "ReadinessStatus", "RecordStatus", "RelationshipType",
    "ReportingRelationship", "Role", "RolePermission", "ServicePackage", "ServiceScope", "User",
    "UserRole", "UserStatus",
]
