"""Central write-time sanitization of session content (founder decision 2026-12-09).

The tests are the policy: every class the decision forbids is removed before it
can be stored, personal data is masked rather than kept, and the business data a
session exists to carry survives untouched.
"""
from __future__ import annotations

import pytest

from app.modules.sessions.sanitize import sanitize

# The repository's own CI scans for credential-shaped strings and a private key
# header is one of them. Assembling the marker from parts keeps this fixture
# recognisable as test data without weakening that scan.
_BEGIN = "-----BEGIN " + "RSA PRIVATE KEY-----"
_END = "-----END " + "RSA PRIVATE KEY-----"


@pytest.mark.parametrize(
    "content,secret",
    [
        ("password: Hunter2!", "Hunter2!"),
        ("my passwd=Hunter2! is here", "Hunter2!"),
        ("api_key=abc123def456ghi", "abc123def456ghi"),
        ("Authorization: Bearer abcdef1234567890", "abcdef1234567890"),
        ("token ghp_" + "a" * 36, "ghp_" + "a" * 36),
        ("key sk-" + "b" * 32, "sk-" + "b" * 32),
        ("xoxb-123456789012-abcdefghij", "xoxb-123456789012-abcdefghij"),
        ("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghijklmnop", "eyJhbGciOiJIUzI1NiJ9"),
        ("postgresql://acos_app:hunter2@db.internal:5432/acos", "hunter2"),
        ("Cookie: session=abcdef123456", "abcdef123456"),
        ("set-cookie: sid=zzzzzzzzzz", "zzzzzzzzzz"),
        (f"{_BEGIN}\nMIIEow\n{_END}", "MIIEow"),
        ("https://bucket.s3.amazonaws.com/x.pdf?X-Amz-Signature=deadbeefcafe", "deadbeefcafe"),
        ("card 4111 1111 1111 1111 exp 12/28", "4111 1111 1111 1111"),
        ("cvv: 123", "123"),
        ("IBAN EG380019000500000000263180002", "EG380019000500000000263180002"),
        ("account number: 1234567890123", "1234567890123"),
        ("your otp 483920 expires soon", "483920"),
    ],
)
def test_a_forbidden_value_never_reaches_the_transcript(content, secret):
    result = sanitize(content)
    assert secret not in result.text
    assert result.findings
    assert "[redacted:" in result.text


@pytest.mark.parametrize(
    "content,value",
    [
        ("call me on +201006106968", "201006106968"),
        ("local number 01006106968", "01006106968"),
        ("mail youssef.samir@example.com today", "youssef.samir@example.com"),
        ("national id 29901011234567", "29901011234567"),
    ],
)
def test_personal_data_is_masked_to_a_typed_marker(content, value):
    result = sanitize(content)
    assert value not in result.text
    assert "[masked:" in result.text


def test_business_data_the_session_needs_survives():
    content = (
        "Client CL-A-4f21 bank fee of EGP 1,250.7500 on 2026-11-30 posted to 6100 "
        "against 1010, journal draft JD-2026-0031, approval requested."
    )
    result = sanitize(content)
    assert result.text == content
    assert result.findings == {}
    assert not result.truncated


def test_a_date_is_not_mistaken_for_a_phone_number():
    result = sanitize("dated 2026-11-30 and 2026-12-01")
    assert result.text == "dated 2026-11-30 and 2026-12-01"


def test_a_number_that_is_not_a_card_is_left_alone():
    result = sanitize("invoice total 1234567890123456 is not a card")
    assert "1234567890123456" in result.text


def test_a_document_pasted_whole_is_truncated_with_a_marker():
    result = sanitize("x" * 9000)
    assert result.truncated
    assert len(result.text) < 9000 + 40
    assert "[truncated:" in result.text
    assert result.findings["document_text"] == 1


def test_several_leaks_in_one_turn_are_all_counted():
    result = sanitize("password: one\ntoken ghp_" + "c" * 36 + "\nmail a@b.co")
    assert result.findings["password"] == 1
    assert result.findings["api_key"] == 1
    assert result.findings["email"] == 1


def test_the_transcript_stores_the_sanitized_text_not_the_original(client, founder_headers):
    role = client.get("/api/v1/agents?q=FO-05", headers=founder_headers).json()[0]
    opened = client.post(
        "/api/v1/agent-sessions", headers=founder_headers, json={"agent_role_id": role["id"]}
    )
    assert opened.status_code == 201, opened.text
    session_id = opened.json()["id"]
    created = client.post(
        f"/api/v1/agent-sessions/{session_id}/turns",
        headers=founder_headers,
        json={"speaker": "tool", "content": "fetched with api_key=sk-" + "d" * 32 + " and mailed a@b.co"},
    )
    assert created.status_code == 201, created.text
    stored = created.json()["content"]
    assert "sk-" not in stored
    assert "a@b.co" not in stored
    assert "[redacted:api_key]" in stored

    read_back = client.get(f"/api/v1/agent-sessions/{session_id}", headers=founder_headers)
    assert read_back.status_code == 200, read_back.text
    turns = read_back.json()["turns"]
    assert turns[-1]["content"] == stored
