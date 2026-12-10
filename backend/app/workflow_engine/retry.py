"""Retry policy (TIS-001 Part 12.4).

The policy is data: each failure category decides whether the engine retries,
how many times, and how long it waits. No policy may override an approval
requirement - a step that needs an approval fails rather than retrying.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass


class FailureCategory(str, enum.Enum):
    TEMPORARY_NETWORK = "temporary_network"
    RATE_LIMIT = "rate_limit"
    INVALID_INPUT = "invalid_input"
    AUTHORIZATION_FAILURE = "authorization_failure"
    MODEL_OUTPUT_VALIDATION = "model_output_validation"
    UNKNOWN_FINANCIAL_RESULT = "unknown_financial_result"
    UNREGISTERED_EXECUTOR = "unregistered_executor"


class StepError(Exception):
    """An executor failure with the category that drives the retry decision."""

    def __init__(self, message: str, category: FailureCategory = FailureCategory.INVALID_INPUT):
        super().__init__(message)
        self.message = message
        self.category = category


class TransientError(StepError):
    def __init__(self, message: str = "temporary failure"):
        super().__init__(message, FailureCategory.TEMPORARY_NETWORK)


class RateLimited(StepError):
    def __init__(self, message: str = "rate limited", retry_after_seconds: int | None = None):
        super().__init__(message, FailureCategory.RATE_LIMIT)
        self.retry_after_seconds = retry_after_seconds


class InvalidInput(StepError):
    def __init__(self, message: str = "invalid input"):
        super().__init__(message, FailureCategory.INVALID_INPUT)


class AuthorizationFailure(StepError):
    def __init__(self, message: str = "not authorized"):
        super().__init__(message, FailureCategory.AUTHORIZATION_FAILURE)


class ModelOutputInvalid(StepError):
    def __init__(self, message: str = "model output failed validation"):
        super().__init__(message, FailureCategory.MODEL_OUTPUT_VALIDATION)


class UnknownFinancialResult(StepError):
    def __init__(self, message: str = "external result unknown"):
        super().__init__(message, FailureCategory.UNKNOWN_FINANCIAL_RESULT)


class MissingExecutor(StepError):
    """No executor is registered for the task type (finding F-08, remediation R1).

    Fail closed. With no executor there is no work to do, so the placeholder that
    used to answer success recorded a completed step and a successful run for a
    workflow that did nothing. Registration is the only way in, and its absence is
    terminal: nothing about a later attempt can register an executor.
    """

    def __init__(self, task_type: str):
        super().__init__(
            f"no executor is registered for task type {task_type}",
            FailureCategory.UNREGISTERED_EXECUTOR,
        )
        self.task_type = task_type


@dataclass(frozen=True)
class RetryDecision:
    retry: bool
    delay_seconds: int
    reason: str


# TIS-001 Part 12.4, one line per bullet in the document.
POLICY: dict[FailureCategory, tuple[int, int]] = {
    # category: (max attempts, backoff seconds)
    FailureCategory.TEMPORARY_NETWORK: (3, 1),
    FailureCategory.RATE_LIMIT: (3, 2),
    FailureCategory.MODEL_OUTPUT_VALIDATION: (1, 0),  # one controlled correction
    FailureCategory.INVALID_INPUT: (0, 0),
    FailureCategory.AUTHORIZATION_FAILURE: (0, 0),
    FailureCategory.UNKNOWN_FINANCIAL_RESULT: (0, 0),
    FailureCategory.UNREGISTERED_EXECUTOR: (0, 0),
}


def decide(category: FailureCategory, attempt: int, retry_after_seconds: int | None = None) -> RetryDecision:
    """``attempt`` is the number of attempts already made (1 after the first)."""
    max_attempts, backoff = POLICY[category]
    if attempt >= max_attempts:
        if category is FailureCategory.UNKNOWN_FINANCIAL_RESULT:
            return RetryDecision(False, 0, "stop and reconcile before retrying")
        return RetryDecision(False, 0, f"no automatic retry for {category.value}")
    delay = retry_after_seconds if retry_after_seconds is not None else backoff * attempt
    return RetryDecision(True, delay, f"retry {category.value} after {delay}s")
