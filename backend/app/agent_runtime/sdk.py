"""OpenAI Agents SDK integration (TIS-001 Milestone 5, Parts 10.4 and 11.3).

The SDK runs the agent loop: it asks a model for the next turn, executes the tool
calls that come back, and stops when the model answers. Two things stay ours:

* The model transport. ``CosModel`` implements the SDK's ``Model`` interface on
  top of the runtime's own ``ModelClient``, so the request, the token counts and
  therefore the cost attribution are the same records the runtime already writes.
  Swapping to the SDK does not open a second, unaccounted path to the provider.
* Every tool. Each SDK function tool calls ``gateway.execute``, which is where
  permissions, tenant scope, the kill switch, idempotency and the audit trail
  live. The SDK decides when to call a tool; it does not decide whether the
  agent may.

Nothing here needs an API key to be exercised: ``CosModel`` is driven by any
``ModelClient``, and the tests give it a scripted one.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import Callable
from typing import Any

from agents import Agent, FunctionTool, RunConfig, Runner
from agents.items import ResponseFunctionToolCall, ResponseOutputMessage, ResponseOutputText
from agents.models.interface import Model, ModelResponse as SdkModelResponse, ModelTracing
from agents.usage import Usage

from app.agent_runtime.client import ModelClient, ModelResponse


def _chat_messages(system_instructions: str | None, items: Any) -> list[dict]:
    """The SDK's input items as the chat messages our client already speaks."""
    messages: list[dict] = []
    if system_instructions:
        messages.append({"role": "system", "content": system_instructions})
    if isinstance(items, str):
        messages.append({"role": "user", "content": items})
        return messages
    for item in items or []:
        if isinstance(item, str):
            messages.append({"role": "user", "content": item})
            continue
        kind = item.get("type") if isinstance(item, dict) else getattr(item, "type", None)
        if kind == "function_call_output":
            output = item.get("output") if isinstance(item, dict) else getattr(item, "output", "")
            call_id = item.get("call_id") if isinstance(item, dict) else getattr(item, "call_id", None)
            messages.append({"role": "tool", "tool_call_id": call_id, "content": str(output)})
            continue
        if kind == "function_call":
            messages.append(
                {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": item.get("call_id") if isinstance(item, dict) else getattr(item, "call_id", None),
                            "type": "function",
                            "function": {
                                "name": item.get("name") if isinstance(item, dict) else getattr(item, "name", ""),
                                "arguments": item.get("arguments") if isinstance(item, dict) else getattr(item, "arguments", "{}"),
                            },
                        }
                    ],
                }
            )
            continue
        role = item.get("role", "user") if isinstance(item, dict) else getattr(item, "role", "user")
        content = item.get("content") if isinstance(item, dict) else getattr(item, "content", "")
        messages.append({"role": role, "content": content})
    return messages


def _chat_tools(tools: list[Any]) -> list[dict]:
    """SDK tools as the function definitions our client sends to the provider."""
    definitions = []
    for tool in tools or []:
        name = getattr(tool, "name", None)
        schema = getattr(tool, "params_json_schema", None)
        if not name or schema is None:
            continue
        definitions.append(
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": getattr(tool, "description", "") or "",
                    "parameters": schema,
                },
            }
        )
    return definitions


def _sdk_response(response: ModelResponse) -> SdkModelResponse:
    """One turn from our client as the SDK's own response items."""
    output: list[Any] = []
    if response.content:
        output.append(
            ResponseOutputMessage(
                id=f"msg_{uuid.uuid4().hex[:16]}",
                content=[ResponseOutputText(text=response.content, type="output_text", annotations=[])],
                role="assistant",
                status="completed",
                type="message",
            )
        )
    for call in response.tool_calls:
        output.append(
            ResponseFunctionToolCall(
                arguments=call.get("arguments") or "{}",
                call_id=call.get("id") or f"call_{uuid.uuid4().hex[:16]}",
                name=call.get("name") or "",
                type="function_call",
            )
        )
    return SdkModelResponse(
        output=output,
        usage=Usage(
            requests=1,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            total_tokens=response.input_tokens + response.output_tokens,
        ),
        response_id=response.response_id,
    )


class CosModel(Model):
    """The SDK's model seam, answered by this runtime's own client."""

    def __init__(self, client: ModelClient) -> None:
        self.client = client

    @property
    def model_name(self) -> str:
        return getattr(self.client, "model_name", "")

    async def get_response(
        self,
        system_instructions: str | None,
        input: Any,
        model_settings: Any,
        tools: list[Any],
        output_schema: Any,
        handoffs: list[Any],
        tracing: ModelTracing,
        **kwargs: Any,
    ) -> SdkModelResponse:
        messages = _chat_messages(system_instructions, input)
        definitions = _chat_tools(tools) or None
        response = await asyncio.to_thread(self.client.complete, messages, tools=definitions)
        return _sdk_response(response)

    async def stream_response(self, *args: Any, **kwargs: Any):
        raise NotImplementedError(
            "this integration does not stream; the runner calls get_response"
        )
        yield  # pragma: no cover - makes the method an async generator


def _invoker(name: str, execute: Callable[[str, dict], dict]) -> Callable[[Any, str], Any]:
    """One SDK function tool, answered by the gateway.

    A refusal (no permission, suspended control, tenant mismatch, a validation
    failure) is an answer the model should see and can act on, so it comes back
    as the tool's result. An unexpected exception is a defect and is left to
    fail the run loudly rather than be dressed up as a tool error.
    """

    async def invoke(context: Any, arguments: str) -> str:
        payload = json.loads(arguments) if arguments else {}
        try:
            result = await asyncio.to_thread(execute, name, payload)
        except Exception as refusal:
            # gateway.ToolError and the domain errors both carry a code; a plain
            # exception carries none and is a defect, so it is re-raised.
            code = getattr(refusal, "code", None)
            if code is None:
                raise
            return json.dumps(
                {
                    "refused": code,
                    "message": getattr(refusal, "message", str(refusal)),
                    "details": getattr(refusal, "details", {}) or {},
                },
                default=str,
            )
        return json.dumps(result, default=str)

    return invoke


def build_agent(
    *,
    name: str,
    instructions: str,
    client: ModelClient,
    tool_specs: list[dict],
    execute: Callable[[str, dict], dict],
) -> Agent:
    """An SDK agent whose tools all run through the gateway.

    ``tool_specs`` are the definitions ``gateway.tool_definitions`` already
    produces, and ``execute`` is the caller's bound ``gateway.execute``.
    """
    tools = [
        FunctionTool(
            name=spec["function"]["name"],
            description=spec["function"].get("description", ""),
            params_json_schema=spec["function"]["parameters"],
            on_invoke_tool=_invoker(spec["function"]["name"], execute),
        )
        for spec in tool_specs
    ]
    return Agent(name=name, instructions=instructions, model=CosModel(client), tools=tools)


async def run_agent(agent: Agent, prompt: str) -> Any:
    """Run one turn to completion and return the SDK's result."""
    return await Runner.run(agent, prompt, run_config=RunConfig(tracing_disabled=True))


def run_agent_sync(agent: Agent, prompt: str) -> Any:
    return asyncio.run(run_agent(agent, prompt))
