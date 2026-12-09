"""Environment guards (Founder decision, 2026-12-09).

Three guards are exercised here against the live configuration and the live
database: local auth outside development, the PostgreSQL 19 pin, and the
refusal to store real client data while the flag is off.
"""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine

from app.core.config import Settings, settings
from app.core.pg_version import DatabaseVersionError, assert_postgres_19, major_version, server_version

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
        allow_postgres_version_mismatch=False,
    )
    candidate.assert_runtime_safe()


def test_a_weak_secret_is_refused_outside_development():
    candidate = Settings(environment="staging", auth_provider="oidc", jwt_secret="short")
    with pytest.raises(RuntimeError) as excinfo:
        candidate.assert_runtime_safe()
    assert "JWT_SECRET" in str(excinfo.value)


def test_the_postgres_override_cannot_be_enabled_outside_development():
    candidate = Settings(
        environment="production",
        auth_provider="oidc",
        jwt_secret=STRONG_SECRET,
        oidc_issuer="https://example.eu.auth0.com/",
        oidc_audience="acos",
        allow_postgres_version_mismatch=True,
    )
    with pytest.raises(RuntimeError) as excinfo:
        candidate.assert_runtime_safe()
    assert "ALLOW_POSTGRES_VERSION_MISMATCH" in str(excinfo.value)


def test_requiring_postgres_19_cannot_be_switched_off_outside_development():
    candidate = Settings(
        environment="production",
        auth_provider="oidc",
        jwt_secret=STRONG_SECRET,
        oidc_issuer="https://example.eu.auth0.com/",
        oidc_audience="acos",
        require_postgres_19=False,
    )
    with pytest.raises(RuntimeError) as excinfo:
        candidate.assert_runtime_safe()
    assert "REQUIRE_POSTGRES_19" in str(excinfo.value)


def test_development_accepts_local_auth():
    Settings(environment="development", auth_provider="local").assert_runtime_safe()


def test_the_version_guard_reads_the_live_server():
    engine = create_engine(settings.database_url, future=True)
    version = server_version(engine)
    assert "PostgreSQL" in version
    # This sandbox runs PostgreSQL 16, so the guard must refuse without the
    # development override.
    assert major_version(version) != 19
    assert assert_postgres_19(engine) == version  # override is on in tests


def test_the_version_guard_refuses_a_server_that_is_not_19(monkeypatch):
    monkeypatch.setattr(settings, "allow_postgres_version_mismatch", False)
    engine = create_engine(settings.database_url, future=True)
    with pytest.raises(DatabaseVersionError) as excinfo:
        assert_postgres_19(engine)
    assert "PostgreSQL 19 is required" in str(excinfo.value)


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
