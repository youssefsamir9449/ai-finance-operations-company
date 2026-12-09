"""Domain errors mapped to HTTP responses by the API layer."""
from __future__ import annotations


class DomainError(Exception):
    status_code = 400
    code = "domain_error"

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFound(DomainError):
    status_code = 404
    code = "not_found"


class Conflict(DomainError):
    status_code = 409
    code = "conflict"


class Forbidden(DomainError):
    status_code = 403
    # TIS-001 Part 6.2 uses PERMISSION_DENIED for "the requested action is not
    # authorized", which is exactly this case.
    code = "permission_denied"


class Unauthorized(DomainError):
    status_code = 401
    code = "unauthorized"


class ValidationFailure(DomainError):
    status_code = 422
    code = "validation_failed"


class ApprovalRequired(DomainError):
    """A restricted action was attempted without an approved approval request."""

    status_code = 409
    code = "approval_required"


class RuleViolation(DomainError):
    """A stated business rule blocks the change."""

    status_code = 409
    code = "rule_violation"


class KillSwitchEngaged(DomainError):
    """A Founder-held kill switch suspends this operation (TIS-001 Part 14.6)."""

    status_code = 409
    code = "kill_switch_engaged"


class Unavailable(DomainError):
    """A dependency the request needs is not configured or not reachable."""

    status_code = 503
    code = "unavailable"


class MappingRequired(DomainError):
    """No approved mapping rule covers the transaction; it goes to a human.

    TIS-001 Part 21 F / Founder decision 2026-12-09: a transaction is never
    dropped and never guessed onto a suspense account. It is recorded, marked
    ``mapping_required`` and queued as an exception.
    """

    status_code = 409
    code = "MAPPING_REQUIRED"
