"""Model client (TIS-001 Part 11.3 step 3).

A thin client over the OpenAI chat completions API. The key is read from the
environment at run time and never stored, logged or written into a record.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Protocol

import httpx

from app.core.config import settings


class MissingApiKey(RuntimeError):
    """No model credential is configured, so no model call can be made."""


class ModelCallFailed(RuntimeError):
    """The provider refused the call or answered with an error."""

    def __init__(self, message: str, *, status_code: int | None = None, body: str | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.body = body


@dataclass
class ModelResponse:
    content: str | None
    tool_calls: list[dict] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0
    model: str = ""
    response_id: str | None = None


class ModelClient(Protocol):
    model_name: str

    def complete(
        self,
        messages: list[dict],
        *,
        tools: list[dict] | None = None,
        response_format: dict | None = None,
    ) -> ModelResponse: ...


class OpenAIClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        *,
        base_url: str | None = None,
        timeout: float = 90.0,
    ) -> None:
        if not api_key:
            raise MissingApiKey("OPENAI_API_KEY is not set, so no model call can be made")
        self._api_key = api_key
        self.model_name = model
        self._base_url = (base_url or settings.openai_base_url).rstrip("/")
        self._timeout = timeout

    def complete(
        self,
        messages: list[dict],
        *,
        tools: list[dict] | None = None,
        response_format: dict | None = None,
    ) -> ModelResponse:
        payload: dict = {"model": self.model_name, "messages": messages}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        if response_format:
            payload["response_format"] = response_format

        response = httpx.post(
            f"{self._base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=self._timeout,
        )
        if response.status_code >= 400:
            detail = response.text[:500]
            raise ModelCallFailed(
                f"the model provider answered {response.status_code}",
                status_code=response.status_code,
                body=detail,
            )

        body = response.json()
        choice = (body.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        usage = body.get("usage") or {}
        details = usage.get("prompt_tokens_details") or {}
        tool_calls = []
        for call in message.get("tool_calls") or []:
            tool_calls.append(
                {
                    "id": call.get("id"),
                    "name": (call.get("function") or {}).get("name"),
                    "arguments": (call.get("function") or {}).get("arguments") or "{}",
                }
            )
        return ModelResponse(
            content=message.get("content"),
            tool_calls=tool_calls,
            input_tokens=int(usage.get("prompt_tokens") or 0),
            output_tokens=int(usage.get("completion_tokens") or 0),
            cached_tokens=int(details.get("cached_tokens") or 0),
            model=body.get("model") or self.model_name,
            response_id=body.get("id"),
        )


def client_from_environment(model: str | None = None) -> ModelClient:
    """The configured client, or a clean failure naming the missing variable."""
    api_key = settings.openai_api_key.strip()
    if not api_key:
        raise MissingApiKey(
            "OPENAI_API_KEY is not set in this process, so no model call can be made"
        )
    return OpenAIClient(api_key, model or settings.openai_model)


def parse_json_output(content: str | None) -> dict:
    if not content:
        raise ValueError("the model returned no content")
    text = content.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text)
