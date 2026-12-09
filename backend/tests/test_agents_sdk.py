"""The OpenAI Agents SDK integration (Milestone 5, Parts 10.4 and 11.3).

No API key and no network: the SDK's loop is driven by ``CosModel`` over a
scripted ``ModelClient``, which is exactly the seam a live call would use.
"""
from __future__ import annotations

from app.agent_runtime import sdk
from app.agent_runtime.client import ModelResponse


class ScriptedClient:
    """Answers with a tool call first, then with the final message."""

    model_name = "scripted-model"

    def __init__(self, script: list[ModelResponse]) -> None:
        self.script = list(script)
        self.calls: list[list[dict]] = []
        self.tools: list[list[dict] | None] = []

    def complete(self, messages, *, tools=None, response_format=None):
        self.calls.append(messages)
        self.tools.append(tools)
        return self.script.pop(0)


def _tool_specs():
    return [
        {
            "type": "function",
            "function": {
                "name": "get_task_status",
                "description": "read tool get_task_status",
                "parameters": {
                    "type": "object",
                    "properties": {"task_id": {"type": "string"}},
                    "required": ["task_id"],
                },
            },
        }
    ]


def test_the_sdk_loop_runs_our_tool_through_the_gateway():
    executed: list[tuple[str, dict]] = []

    def execute(name, payload):
        executed.append((name, payload))
        return {"status": "in_progress"}

    client = ScriptedClient(
        [
            ModelResponse(
                content=None,
                tool_calls=[
                    {"id": "call_1", "name": "get_task_status", "arguments": '{"task_id": "T-1"}'}
                ],
                input_tokens=11,
                output_tokens=3,
            ),
            ModelResponse(content="the task is in progress", input_tokens=7, output_tokens=4),
        ]
    )
    agent = sdk.build_agent(
        name="Scripted agent",
        instructions="Answer briefly.",
        client=client,
        tool_specs=_tool_specs(),
        execute=execute,
    )
    result = sdk.run_agent_sync(agent, "what is T-1 doing?")

    assert result.final_output == "the task is in progress"
    assert executed == [("get_task_status", {"task_id": "T-1"})]
    # The provider saw the tool definition, and the second turn carried the result.
    assert client.tools[0] and client.tools[0][0]["function"]["name"] == "get_task_status"
    second_turn = client.calls[1]
    assert any(message.get("role") == "tool" for message in second_turn)
    assert second_turn[0] == {"role": "system", "content": "Answer briefly."}


def test_the_sdk_result_carries_the_tokens_our_client_reported():
    client = ScriptedClient([ModelResponse(content="done", input_tokens=40, output_tokens=9)])
    agent = sdk.build_agent(
        name="Scripted agent",
        instructions="Answer.",
        client=client,
        tool_specs=[],
        execute=lambda name, payload: {},
    )
    result = sdk.run_agent_sync(agent, "hello")

    usage = result.context_wrapper.usage
    assert usage.input_tokens == 40
    assert usage.output_tokens == 9
    assert usage.total_tokens == 49


def test_a_tool_that_the_gateway_refuses_does_not_stop_the_run():
    """A refusal is a normal tool result; the SDK hands it back to the model."""
    from app.agent_runtime.gateway import ToolError

    def execute(name, payload):
        raise ToolError("tool_not_permitted", "get_task_status is not permitted")

    client = ScriptedClient(
        [
            ModelResponse(
                content=None,
                tool_calls=[{"id": "call_1", "name": "get_task_status", "arguments": "{}"}],
            ),
            ModelResponse(content="I could not read that task"),
        ]
    )
    agent = sdk.build_agent(
        name="Scripted agent",
        instructions="Answer.",
        client=client,
        tool_specs=_tool_specs(),
        execute=execute,
    )
    result = sdk.run_agent_sync(agent, "read T-1")
    assert result.final_output == "I could not read that task"
    # The refusal reached the model as a tool result, not as a crashed run.
    tool_message = [m for m in client.calls[1] if m.get("role") == "tool"][0]
    assert "tool_not_permitted" in tool_message["content"]


def test_an_unexpected_error_in_a_tool_fails_the_run_loudly():
    """A defect must not be dressed up as a tool refusal."""

    def execute(name, payload):
        raise ZeroDivisionError("boom")

    client = ScriptedClient(
        [
            ModelResponse(
                content=None,
                tool_calls=[{"id": "call_1", "name": "get_task_status", "arguments": "{}"}],
            ),
            ModelResponse(content="unreachable"),
        ]
    )
    agent = sdk.build_agent(
        name="Scripted agent",
        instructions="Answer.",
        client=client,
        tool_specs=_tool_specs(),
        execute=execute,
    )
    import pytest

    with pytest.raises(Exception):
        sdk.run_agent_sync(agent, "read T-1")


def test_the_adapter_converts_messages_and_tool_definitions():
    messages = sdk._chat_messages(
        "system text",
        [
            {"role": "user", "content": "hello"},
            {"type": "function_call", "call_id": "c1", "name": "get_task_status", "arguments": "{}"},
            {"type": "function_call_output", "call_id": "c1", "output": "{\"status\": \"done\"}"},
        ],
    )
    assert messages[0] == {"role": "system", "content": "system text"}
    assert messages[1] == {"role": "user", "content": "hello"}
    assert messages[2]["tool_calls"][0]["function"]["name"] == "get_task_status"
    assert messages[3] == {"role": "tool", "tool_call_id": "c1", "content": "{\"status\": \"done\"}"}
