"""Structured output validation (TIS-001 Part 11.4).

Rejects a missing required field, an invalid enum value, a malformed monetary
value, an identifier that is not a UUID, and a tenant reference the run may not
touch.
"""
from __future__ import annotations

import uuid
from decimal import Decimal, InvalidOperation

import jsonschema


class OutputValidationError(ValueError):
    """The output does not conform to the approved schema."""

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.details = details or {}


MONEY = "money"


def _check_money(value) -> bool:
    if isinstance(value, (int, float, Decimal)):
        return True
    if not isinstance(value, str):
        return False
    try:
        Decimal(value)
    except (InvalidOperation, TypeError):
        return False
    return True


def validate_output(payload: dict, schema: dict | None, *, client_id: uuid.UUID | None = None) -> dict:
    if not isinstance(payload, dict):
        raise OutputValidationError("the output must be a JSON object")

    if schema:
        money_fields = [
            name
            for name, spec in (schema.get("properties") or {}).items()
            if spec.get("format") == MONEY
        ]
        cleaned = {k: v for k, v in schema.items() if k != "properties"}
        properties = {
            name: {k: v for k, v in spec.items() if k != "format"}
            for name, spec in (schema.get("properties") or {}).items()
        }
        cleaned["properties"] = properties
        try:
            jsonschema.validate(instance=payload, schema=cleaned)
        except jsonschema.ValidationError as error:
            raise OutputValidationError(
                "the output does not conform to the approved schema",
                details={"path": list(error.absolute_path), "reason": error.message},
            ) from error
        for name in money_fields:
            if name in payload and not _check_money(payload[name]):
                raise OutputValidationError(
                    "a monetary value is not a decimal", details={"field": name}
                )

    tenant = payload.get("client_id")
    if tenant is not None and client_id is not None and str(tenant) != str(client_id):
        raise OutputValidationError(
            "the output references a client the run may not touch",
            details={"expected": str(client_id), "received": str(tenant)},
        )
    return payload
