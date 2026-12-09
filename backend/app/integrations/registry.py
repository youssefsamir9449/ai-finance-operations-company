"""Adapter registry: one adapter per provider code, no provider assumed present."""
from __future__ import annotations

from app.integrations.base import Capability, IntegrationAdapter


class AdapterRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, IntegrationAdapter] = {}

    def register(self, adapter: IntegrationAdapter) -> None:
        code = adapter.provider_code
        if code in self._adapters:
            raise ValueError(f"an adapter for {code} is already registered")
        self._adapters[code] = adapter

    def get(self, provider_code: str) -> IntegrationAdapter:
        try:
            return self._adapters[provider_code]
        except KeyError:
            raise KeyError(f"no adapter registered for {provider_code}") from None

    def codes(self) -> list[str]:
        return sorted(self._adapters)

    def supporting(self, capability: Capability) -> list[str]:
        """Which registered providers can actually do this, per Part 13.1."""
        return sorted(
            code for code, adapter in self._adapters.items() if adapter.supports(capability)
        )

    def clear(self) -> None:
        self._adapters.clear()


registry = AdapterRegistry()
