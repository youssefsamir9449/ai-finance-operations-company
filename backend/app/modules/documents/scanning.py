"""Malware scanning gate for uploaded files (Founder decision 2026-12-09).

A file is ``pending_scan`` from the moment its bytes land. It becomes ``clean``
or ``quarantined`` and nothing else, and extraction only ever runs on a clean
file. When no scanner is provisioned the check fails closed: the file stays
``pending_scan`` and the request is refused, because an unscanned file is not a
file anyone may process.

No scanner is provisioned in this environment, so the live call is unavailable
and says so. The cycle itself is exercised with a stand-in scanner in tests.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from app.core.exceptions import DomainError

PENDING = "pending_scan"
CLEAN = "clean"
QUARANTINED = "quarantined"
SCAN_STATES = (PENDING, CLEAN, QUARANTINED)


class ScannerUnavailable(DomainError):
    """No scanner is configured; the file cannot be cleared, so it is not used."""

    status_code = 503
    code = "SCANNER_UNAVAILABLE"


@dataclass
class ScanResult:
    verdict: str
    engine: str | None = None
    signature: str | None = None


Scanner = Callable[[bytes], ScanResult]


def configured_scanner() -> Scanner | None:
    """The scanner this deployment can actually reach, or None."""
    return None


def scan(verdict: str) -> ScanResult:  # pragma: no cover - test stand-in shape
    return ScanResult(verdict=verdict, engine="stand-in")


def run_scan(content: bytes, scanner: Scanner | None = None) -> ScanResult:
    scanner = scanner or configured_scanner()
    if scanner is None:
        raise ScannerUnavailable(
            "no malware scanner is provisioned, so the file cannot be cleared and will not be processed"
        )
    result = scanner(content)
    if result.verdict not in (CLEAN, QUARANTINED):
        raise ScannerUnavailable(
            "the scanner did not return a decisive verdict; the file stays pending",
            details={"verdict": result.verdict},
        )
    return result
