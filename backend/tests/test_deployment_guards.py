"""Environment guards (Founder decision, 2026-12-09).

Three guards are exercised here against the live configuration and the live
database: local auth outside development, the PostgreSQL 19 pin, and the
refusal to store real client data while the flag is off.
"""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine

from app.core.config import Settings, settings
from app.core.pg_version import (
    TARGET_MAJOR,
    major_version,
    report_postgres_version,
    server_version,
    version_report,
)

STRONG_SECRET = "a-secret-value-that-is-long-enough-for-production"


def test_local_auth_is_refused_outside_development():
    for environment in ("staging", "production"):
        candidate = Settings(
            environment=environment,
            auth_provider="local",
            jwt_secret=STRONG_SECRET,
            oidc_issuer="https://example.eu.auth0.com/",
            oidc_audience="acos",
        )
        with pytest.raises(RuntimeError) as excinfo:
            candidate.assert_runtime_safe()
        assert "AUTH_PROVIDER=oidc" in str(excinfo.value)


def test_oidc_with_a_strong_secret_is_accepted_outside_development():
    candidate = Settings(
        environment="production",
        auth_provider="oidc",
        jwt_secret=STRONG_SECRET,
        oidc_issuer="https://example.eu.auth0.com/",
        oidc_audience="acos",
    )
    candidate.assert_runtime_safe()


def test_a_weak_secret_is_refused_outside_development():
    candidate = Settings(environment="staging", auth_provider="oidc", jwt_secret="short")
    with pytest.raises(RuntimeError) as excinfo:
        candidate.assert_runtime_safe()
    assert "JWT_SECRET" in str(excinfo.value)


def test_the_server_version_is_reported_against_the_target():
    engine = create_engine(settings.database_url, future=True)
    version = server_version(engine)
    assert "PostgreSQL" in version
    # Reporting, not gating: the call returns the version whatever it is.
    assert report_postgres_version(engine) == version

    line = version_report(version)
    assert "postgresql version" in line
    if major_version(version) != TARGET_MAJOR:
        assert "not the target version" in line
        assert str(TARGET_MAJOR) in line


def test_an_unreadable_version_is_reported_and_does_not_crash(monkeypatch):
    import app.core.pg_version as pg

    class Broken:
        def connect(self):
            raise RuntimeError("no route to server")

    assert pg.report_postgres_version(Broken()) == "unknown"


def test_the_version_bypass_variable_cannot_come_back():
    """The founder's decision: a gate every environment bypasses is not a gate.

    The name is assembled from parts so this scan cannot match its own text.
    """
    import pathlib

    bypass = "ALLOW_" + "POSTGRES_" + "VERSION_MISMATCH"
    root = pathlib.Path(__file__).resolve().parents[1]
    offenders = []
    for path in root.rglob("*"):
        if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts:
            continue
        if path.name == pathlib.Path(__file__).name:
            continue
        if path.suffix not in {".py", ".yml", ".yaml", ".md", ".txt", ".ini", ".toml"}:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if bypass in text:
            offenders.append(str(path.relative_to(root)))
    assert offenders == []


def test_development_accepts_local_auth():
    Settings(environment="development", auth_provider="local").assert_runtime_safe()


def test_a_client_record_must_be_marked_synthetic(client, founder_headers):
    refused = client.post(
        "/api/v1/clients",
        headers=founder_headers,
        json={"client_code": "CL-REAL-1", "legal_name": "Real Data Ltd"},
    )
    assert refused.status_code in (400, 409), refused.text
    assert "synthetic" in refused.json()["error"]["message"]

    allowed = client.post(
        "/api/v1/clients",
        headers=founder_headers,
        json={
            "client_code": "CL-SYNTH-1",
            "legal_name": "Synthetic Data Ltd",
            "data_classification": "synthetic",
        },
    )
    assert allowed.status_code == 201, allowed.text
    assert allowed.json()["data_classification"] == "synthetic"


def test_real_client_data_can_be_enabled_explicitly(client, founder_headers, monkeypatch):
    monkeypatch.setattr(settings, "allow_real_client_data", True)
    allowed = client.post(
        "/api/v1/clients",
        headers=founder_headers,
        json={"client_code": "CL-REAL-2", "legal_name": "Real Data Two Ltd"},
    )
    assert allowed.status_code == 201, allowed.text
