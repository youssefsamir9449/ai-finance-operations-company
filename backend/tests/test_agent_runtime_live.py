"""One real model call, run only when a key is present in the process.

Skipped in the ordinary suite: no key, no call. The key is never read from a
file here, only from the environment, and nothing about it is recorded.
"""
from __future__ import annotations

import json
import os
import uuid

import pytest
from sqlalchemy import select

from app.agent_runtime.client import client_from_environment
from app.agent_runtime.models import AgentRun, CostRecord, UsageRecord
from app.agent_runtime.runner import run_task
from app.modules.agents.models import AgentPermission, AgentRole, AgentVersion
from app.modules.tasks.models import Task, TaskStatus
from datetime import datetime, timezone

pytestmark = pytest.mark.skipif(
    not os.environ.get("OPENAI_API_KEY"),
    reason="no OPENAI_API_KEY in this process, so no real model call can be made",
)

@pytest.fixture(scope="module", autouse=True)
def _restore_seeded_agent_state(seeded_agent_state):
    """This module approves a seeded version; the seeded draft state is restored after it."""
    return seeded_agent_state


SCHEMA = {
    "type": "object",
    "required": ["summary", "confidence"],
    "properties": {"summary": {"type": "string"}, "confidence": {"type": "string"}},
}


def test_a_real_model_call_completes_a_run(db, two_clients):
    role = db.execute(select(AgentRole).where(AgentRole.agent_code == "FO-01")).scalar_one()
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id).order_by(AgentVersion.version_number)
    ).scalars().first()
    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    version.output_schema = SCHEMA
    version.configuration = {"model_name": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"), "max_model_calls": 3}
    db.add(AgentPermission(agent_role_id=role.id, permission_code="get_client_profile"))
    db.flush()

    task = Task(
        client_id=uuid.UUID(two_clients["a"]),
        task_code=f"LIVE-{uuid.uuid4().hex[:6]}",
        task_type="bank_reconciliation",
        title="Summarise the client record for a reconciliation kickoff",
        status=TaskStatus.PENDING,
    )
    db.add(task)
    db.flush()

    result = run_task(
        db,
        task_id=task.id,
        agent_role_id=role.id,
        client=client_from_environment(version.configuration["model_name"]),
        instructions="Call get_client_profile once, then answer.",
    )

    print("LIVE RESULT", json.dumps({
        "status": result.status,
        "model_calls": result.model_calls,
        "tool_calls": result.tool_calls,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
        "cost_usd": str(result.cost_usd),
        "error": result.error,
        "output": result.output,
    }))

    assert result.status == "completed", result.error
    assert result.model_calls >= 1
    assert result.input_tokens > 0 and result.output_tokens > 0
    assert result.cost_usd > 0
    assert "summary" in result.output

    run = db.get(AgentRun, result.run_id)
    usage = db.execute(select(UsageRecord).where(UsageRecord.agent_run_id == run.id)).scalar_one()
    cost = db.execute(select(CostRecord).where(CostRecord.usage_record_id == usage.id)).scalar_one()
    assert usage.input_tokens == result.input_tokens
    assert cost.amount == result.cost_usd
