"""Agent configuration loader (TIS-001 Part 11.1).

Loads the approved job specification, the approved prompt version, the model
configuration, the tool permissions, the client scope and the input/output
schemas. A draft or suspended configuration is never loaded.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import NotFound, RuleViolation
from app.modules.agents.models import AgentPermission, AgentRole, AgentStatus, AgentVersion


@dataclass(frozen=True)
class AgentConfiguration:
    role: AgentRole
    version: AgentVersion
    model_name: str
    tool_permissions: dict[str, AgentPermission]
    input_schema: dict | None
    output_schema: dict | None
    system_prompt: str
    max_model_calls: int = 6
    max_execution_seconds: int = 120
    extra: dict = field(default_factory=dict)


def load_configuration(
    db: Session,
    agent_role_id: uuid.UUID,
    *,
    version_id: uuid.UUID | None = None,
) -> AgentConfiguration:
    role = db.get(AgentRole, agent_role_id)
    if role is None:
        raise NotFound("agent role not found")
    if role.role_status in (AgentStatus.SUSPENDED, AgentStatus.RETIRED):
        raise RuleViolation(
            f"agent role is {role.role_status.value}; a suspended or retired agent cannot run",
            details={"agent_code": role.agent_code},
        )

    if version_id is not None:
        version = db.get(AgentVersion, version_id)
        if version is None or version.agent_role_id != role.id:
            raise NotFound("agent version not found for this role")
    else:
        version = db.execute(
            select(AgentVersion)
            .where(AgentVersion.agent_role_id == role.id)
            .order_by(AgentVersion.version_number.desc())
        ).scalars().first()
        if version is None:
            raise RuleViolation("agent role has no version", details={"agent_code": role.agent_code})

    if version.status != "approved" or version.approved_at is None:
        raise RuleViolation(
            "only an approved version may run in production",
            details={"agent_code": role.agent_code, "version_number": version.version_number, "status": version.status},
        )

    configuration = version.configuration or {}
    permissions = db.execute(
        select(AgentPermission).where(AgentPermission.agent_role_id == role.id)
    ).scalars().all()

    return AgentConfiguration(
        role=role,
        version=version,
        model_name=configuration.get("model_name") or settings.openai_model,
        tool_permissions={row.permission_code: row for row in permissions},
        input_schema=version.input_schema,
        output_schema=version.output_schema,
        system_prompt=version.system_prompt or "",
        max_model_calls=int(configuration.get("max_model_calls") or settings.agent_max_model_calls),
        max_execution_seconds=int(
            configuration.get("max_execution_seconds") or settings.agent_max_execution_seconds
        ),
        extra=configuration,
    )
