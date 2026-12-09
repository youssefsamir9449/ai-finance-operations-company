"""Central write-time sanitization of agent session content.

Founder decision 2026-12-09, Part 11.6: sanitization happens once, centrally, at
the moment content is written. It is not each agent's responsibility, and it is
not a review step somebody may forget. Nothing reaches the transcript table
without passing through :func:`sanitize`.

Two classes of information, handled differently on purpose:

* Forbidden outright. A credential in a transcript is a leak whether or not the
  session is later deleted, so it is removed and replaced with a typed marker.
* Personal data. Masked, because the task sometimes needs to know that a phone
  number was present, but never the number itself. Internal ids are the way to
  join records, not copied values.

Business and accounting data the task needs is left alone: masking it at random
would break the work the session exists to do. What the decision forbids is the
full text of a document inside a transcript, so content over a stated cap is
truncated with a marker rather than stored whole.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

#: The cap is ours, not the decision's: the decision forbids storing a document's
#: full text in a transcript without naming a length. 8000 characters holds a
#: long message and refuses a contract.
DEFAULT_MAX_CHARS = 8000

FORBIDDEN = "redacted"
MASKED = "masked"


@dataclass
class Sanitized:
    """What was written, and what had to be changed to write it."""

    text: str
    findings: dict[str, int] = field(default_factory=dict)
    truncated: bool = False

    @property
    def changed(self) -> bool:
        return bool(self.findings) or self.truncated


def _rule(label: str, pattern: str, *, flags: int = 0) -> tuple[str, re.Pattern[str]]:
    return label, re.compile(pattern, flags)


# Ordered: the broadest, most destructive patterns run first so that a private
# key block is not half-eaten by the generic secret rule.
_FORBIDDEN_RULES: list[tuple[str, re.Pattern[str]]] = [
    _rule(
        "private_key",
        r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
        flags=re.DOTALL,
    ),
    _rule(
        "connection_string",
        r"(?i)\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis|rediss|amqp|amqps|mssql|sqlserver)"
        r"://[^\s\"'<>]+",
    ),
    _rule(
        "signed_url",
        r"https?://[^\s\"'<>]*(?:X-Amz-Signature|X-Goog-Signature|X-Amz-Credential|Signature=|sig=|se=|token=)"
        r"[^\s\"'<>]*",
    ),
    _rule("authorization_header", r"(?i)\bauthorization\s*:\s*[^\n\r]+"),
    _rule("cookie", r"(?i)\b(?:set-)?cookie\s*:\s*[^\n\r]+"),
    _rule("api_key", r"\b(?:sk|rk)-[A-Za-z0-9_\-]{16,}\b"),
    _rule("api_key", r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    _rule("api_key", r"\bxox[abprs]-[A-Za-z0-9\-]{10,}\b"),
    _rule("api_key", r"\bAIza[0-9A-Za-z_\-]{30,}\b"),
    _rule(
        "api_key",
        r"(?i)\b(?:api[_-]?key|apikey|secret[_-]?key|client[_-]?secret|access[_-]?token|refresh[_-]?token|"
        r"auth[_-]?token)\b\s*[:=]\s*\S+",
    ),
    _rule("jwt", r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\b"),
    _rule("password", r"(?i)\b(?:pass(?:word|wd|phrase)?|pwd)\b\s*[:=]\s*\S+"),
    _rule("otp", r"(?i)\b(?:otp|mfa|2fa|one[-\s]?time (?:code|password)|verification code)\b[^\d\n]{0,12}\d{4,8}\b"),
    _rule("cvv", r"(?i)\bcvv2?\b\s*[:=]?\s*\d{3,4}\b"),
    _rule(
        "bank_account",
        r"(?i)\b(?:account\s*(?:number|no\.?)|acct\.?\s*(?:no\.?)?|iban)\b\s*[:#]?\s*[A-Z]{0,2}[A-Z0-9][A-Z0-9 \-]{6,32}",
    ),
]

# Personal data: masked to a typed marker, never dropped silently, so a reader
# can see that something was there and the transcript still says what happened.
_PERSONAL_RULES: list[tuple[str, re.Pattern[str]]] = [
    _rule("email", r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
    _rule("phone", r"\+\d{8,15}\b"),
    _rule("phone", r"(?<![\d\-])0\d{9,14}(?![\d\-])"),
    _rule("phone", r"\b\d{3}[\s\-]\d{3}[\s\-]\d{4}\b"),
    _rule("national_id", r"\b[23]\d{13}\b"),
    _rule("passport", r"\b[A-Z]{1,2}\d{7,9}\b"),
    _rule("iban", r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"),
]

_CARD_CANDIDATE = re.compile(r"\b(?:\d[ \-]?){13,19}\b")


def _luhn(digits: str) -> bool:
    total = 0
    for index, char in enumerate(reversed(digits)):
        value = int(char)
        if index % 2 == 1:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return total % 10 == 0


def _mask_cards(text: str, findings: dict[str, int]) -> str:
    def replace(match: re.Match[str]) -> str:
        digits = re.sub(r"\D", "", match.group(0))
        if 13 <= len(digits) <= 19 and _luhn(digits):
            findings["payment_card"] = findings.get("payment_card", 0) + 1
            return f"[{FORBIDDEN}:payment_card]"
        return match.group(0)

    return _CARD_CANDIDATE.sub(replace, text)


def sanitize(text: str, *, max_chars: int = DEFAULT_MAX_CHARS) -> Sanitized:
    """Return content safe to store in a transcript, plus what was changed."""
    findings: dict[str, int] = {}
    clean = text or ""

    for label, pattern in _FORBIDDEN_RULES:
        clean, hits = pattern.subn(f"[{FORBIDDEN}:{label}]", clean)
        if hits:
            findings[label] = findings.get(label, 0) + hits

    clean = _mask_cards(clean, findings)

    for label, pattern in _PERSONAL_RULES:
        clean, hits = pattern.subn(f"[{MASKED}:{label}]", clean)
        if hits:
            findings[label] = findings.get(label, 0) + hits

    truncated = len(clean) > max_chars
    if truncated:
        removed = len(clean) - max_chars
        clean = clean[:max_chars] + f"[truncated:{removed} characters]"
        findings["document_text"] = findings.get("document_text", 0) + 1

    return Sanitized(text=clean, findings=findings, truncated=truncated)
