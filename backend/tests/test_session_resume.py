"""Resuming a conversation (TIS-001 Part 11.5).

A session is worth having only if the runtime can continue it. These tests run
the real runner against a scripted model client and check what the second run
actually receives: the earlier turns, in order, cut to the session's own limit,
and nothing at all from a session that is closed.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.agent_runtime.client import ModelResponse
from app.agent_runtime.runner import run_task
from app.core.exceptions import Conflict, ValidationFailure
from app.modules.agents.models import AgentPermission, AgentRole, AgentVersion
from app.modules.sessions.models import AgentSession, AgentSessionTurn
from app.modules.tasks.models import Task, TaskStatus

OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["summary"],
    "properties": {"summary": {"type": "string"}},
}


class ScriptedClient:
    """Answers from a script and keeps every prompt it was given."""

    model_name = "scripted-model"

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def complete(self, messages, *, tools=None, response_format=None):
        self.calls.append(messages)
        return self._responses.pop(0)


@pytest.fixture(scope="module", autouse=True)
def _restore_seeded_agent_state(seeded_agent_state):
    return seeded_agent_state


def _role(db, code: str = "FO-02") -> AgentRole:
    return db.execute(select(AgentRole).where(AgentRole.agent_code == code)).scalar_one()


def _approved(db, role: AgentRole) -> AgentVersion:
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id).order_by(AgentVersion.version_number)
    ).scalars().first()
    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    version.output_schema = OUTPUT_SCHEMA
    version.configuration = {"model_name": "scripted-model", "max_model_calls": 4}
    for code in ("get_client_profile",):
        db.add(AgentPermission(agent_role_id=role.id, permission_code=code))
    db.flush()
    return version


def _task(db, client_id) -> Task:
    task = Task(
        task_code=f"T-RES-{uuid.uuid4().hex[:6]}",
        title="Reconcile the November statement",
        task_type="bank_reconciliation",
        client_id=client_id,
        status=TaskStatus.READY,
        scope_type="client",
    )
    db.add(task)
    db.flush()
    return task


def _session(db, role: AgentRole, client_id, limit: int = 20) -> AgentSession:
    session = AgentSession(
        agent_role_id=role.id,
        client_id=client_id,
        status="open",
        turn_count=0,
        context_turn_limit=limit,
    )
    db.add(session)
    db.flush()
    return session


def _turns(db, session: AgentSession, contents: list[tuple[str, str]]) -> None:
    for index, (speaker, content) in enumerate(contents, start=1):
        db.add(
            AgentSessionTurn(session_id=session.id, sequence=index, speaker=speaker, content=content)
        )
    session.turn_count = len(contents)
    db.flush()


def _prompt(messages) -> str:
    return "\n".join(str(message.get("content", "")) for message in messages)


def test_a_second_run_in_a_session_sees_the_first_turns(db, two_clients):
    role = _role(db)
    _approved(db, role)
    task = _task(db, two_clients["a"])
    session = _session(db, role, two_clients["a"])
    _turns(
        db,
        session,
        [
            ("user", "the November statement is missing a page"),
            ("agent", "I will check the bank feed for the missing page"),
        ],
    )

    client = ScriptedClient([ModelResponse(content='{"summary": "checked"}', tool_calls=[], input_tokens=10, output_tokens=5, model="scripted-model")])
    result = run_task(db, task_id=task.id, agent_role_id=role.id, client=client, session_id=session.id)
    assert result.status == "completed", result.error

    prompt = _prompt(client.calls[0])
    assert "the November statement is missing a page" in prompt
    assert "I will check the bank feed" in prompt
    assert "Conversation so far:" in prompt

    from app.agent_runtime.models import AgentRun

    run = db.get(AgentRun, result.run_id)
    assert run.session_id == session.id
    assert run.input_summary["conversation_turns_used"] == 2
    assert run.input_summary["conversation_turns_total"] == 2
    assert run.input_summary["conversation_turn_limit"] == 20


def test_the_limit_is_the_sessions_and_a_truncated_read_says_so(db, two_clients):
    role = _role(db, "FO-03")
    _approved(db, role)
    task = _task(db, two_clients["a"])
    session = _session(db, role, two_clients["a"], limit=3)
    _turns(db, session, [("user", f"turn {index}") for index in range(1, 8)])

    client = ScriptedClient([ModelResponse(content='{"summary": "ok"}', tool_calls=[], input_tokens=10, output_tokens=5, model="scripted-model")])
    result = run_task(db, task_id=task.id, agent_role_id=role.id, client=client, session_id=session.id)
    assert result.status == "completed", result.error

    prompt = _prompt(client.calls[0])
    assert "turn 7" in prompt and "turn 5" in prompt
    assert "turn 4" not in prompt, "a turn outside the session's limit was read back"
    assert "last 3 of 7 turns" in prompt, "a truncated read did not say it was truncated"

    from app.agent_runtime.models import AgentRun

    run = db.get(AgentRun, result.run_id)
    assert run.input_summary["conversation_turns_used"] == 3
    assert run.input_summary["conversation_turns_total"] == 7

    # Nothing was deleted: the session still holds all seven turns.
    kept = db.execute(
        select(AgentSessionTurn).where(AgentSessionTurn.session_id == session.id)
    ).scalars().all()
    assert len(kept) == 7


def test_a_closed_session_is_not_resumed(db, two_clients):
    role = _role(db, "FO-04")
    _approved(db, role)
    task = _task(db, two_clients["a"])
    session = _session(db, role, two_clients["a"])
    session.status = "closed"
    session.closed_at = datetime.now(timezone.utc)
    db.flush()

    client = ScriptedClient([])
    with pytest.raises(Conflict):
        run_task(db, task_id=task.id, agent_role_id=role.id, client=client, session_id=session.id)
    assert client.calls == [], "a closed session reached the model"


def test_a_session_from_another_role_is_refused(db, two_clients):
    owner = _role(db, "FO-05")
    other = _role(db, "FO-06")
    _approved(db, other)
    task = _task(db, two_clients["a"])
    session = _session(db, owner, two_clients["a"])

    client = ScriptedClient([])
    with pytest.raises(ValidationFailure):
        run_task(db, task_id=task.id, agent_role_id=other.id, client=client, session_id=session.id)


def test_a_run_without_a_session_carries_no_conversation(db, two_clients):
    role = _role(db, "FO-07")
    _approved(db, role)
    task = _task(db, two_clients["a"])

    client = ScriptedClient([ModelResponse(content='{"summary": "ok"}', tool_calls=[], input_tokens=10, output_tokens=5, model="scripted-model")])
    result = run_task(db, task_id=task.id, agent_role_id=role.id, client=client)
    assert result.status == "completed", result.error
    assert "Conversation so far" not in _prompt(client.calls[0])

    from app.agent_runtime.models import AgentRun

    run = db.get(AgentRun, result.run_id)
    assert run.session_id is None


def test_the_run_route_passes_the_session_through(client, founder_headers, db, two_clients):
    """The HTTP path, proven without a model key.

    A closed session is refused before any model client is built, so a 409 here
    shows the route handed the session to the runner rather than dropping it.
    """
    role = _role(db, "FO-08")
    _approved(db, role)
    task = _task(db, two_clients["a"])
    # The API runs in its own session, so the setup has to be committed for it
    # to see the task and the approved version.
    db.commit()

    opened = client.post(
        "/api/v1/agent-sessions",
        headers=founder_headers,
        json={"agent_role_id": str(role.id), "client_id": str(two_clients["a"])},
    )
    assert opened.status_code == 201, opened.text
    session_id = opened.json()["id"]
    assert opened.json()["context_turn_limit"] == 20

    closed = client.post(f"/api/v1/agent-sessions/{session_id}/close", headers=founder_headers)
    assert closed.status_code == 200, closed.text

    refused = client.post(
        f"/api/v1/tasks/{task.id}/run",
        headers=founder_headers,
        json={"agent_role_id": str(role.id), "session_id": session_id},
    )
    assert refused.status_code == 409, refused.text

    unknown = client.post(
        f"/api/v1/tasks/{task.id}/run",
        headers=founder_headers,
        json={"agent_role_id": str(role.id), "session_id": str(uuid.uuid4())},
    )
    assert unknown.status_code == 404, unknown.text
