"""The seam every provider adapter talks through.

An adapter never opens a socket itself: it is handed a :class:`Transport`. That is
what lets an adapter's behaviour be tested against a stub transport with canned
responses, and what keeps "no live connection" true in the test suite. No provider
adapter and no real transport are written yet; this is the seam they will use.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Protocol, runtime_checkable


@dataclass(frozen=True)
class Response:
    status_code: int
    body: Any = None
    headers: Mapping[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return 200 <= self.status_code < 300


@runtime_checkable
class Transport(Protocol):
    """One call, one response. Implementations must not retry silently."""

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        json: Any = None,
    ) -> Response: ...


class TransportError(RuntimeError):
    """The call did not produce an HTTP response at all."""
