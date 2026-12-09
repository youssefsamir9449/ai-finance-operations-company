"""Cross-origin policy for the API.

The dashboard in the published File is served from its own host, so the browser
sends a preflight before any call: a request carrying `Authorization` or a JSON
body is not a simple request. A preflight that fails stops the app before it can
reach the API at all, whatever the API would have answered.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient

from app.core.config import Settings

FILE_ORIGIN = "https://filerevision-01m9e5sv5jm9n6tc63vxdxp97c.instinctusercontent.com"
FILE_PATTERN = r"https://[a-z0-9-]+\.instinctusercontent\.com"


def _app(**overrides: str) -> FastAPI:
    values = {"cors_origins": "http://localhost:5173", "cors_origin_regex": ""}
    values.update(overrides)
    settings = Settings(**values)
    app = FastAPI()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_origin_regex=settings.cors_origin_regex_value,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    @app.post("/api/v1/auth/login")
    def login() -> dict[str, bool]:
        return {"ok": True}

    return app


def _preflight(app: FastAPI, origin: str):
    return TestClient(app).options(
        "/api/v1/auth/login",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,idempotency-key",
        },
    )


def test_a_configured_origin_passes_preflight() -> None:
    response = _preflight(_app(), "http://localhost:5173")
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_an_unlisted_origin_is_refused_by_default() -> None:
    """No pattern configured means no unlisted host, which is the safe default."""
    response = _preflight(_app(), FILE_ORIGIN)
    assert response.status_code == 400
    assert "Disallowed CORS origin" in response.text


def test_a_pattern_admits_the_host_whose_origin_changes_per_build() -> None:
    response = _preflight(_app(cors_origin_regex=FILE_PATTERN), FILE_ORIGIN)
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == FILE_ORIGIN
    assert response.headers["access-control-allow-credentials"] == "true"


def test_a_pattern_does_not_admit_a_lookalike_host() -> None:
    for origin in (
        "https://instinctusercontent.com.evil.example",
        "https://evil.example",
        "http://filerevision-abc.instinctusercontent.com",
    ):
        assert _preflight(_app(cors_origin_regex=FILE_PATTERN), origin).status_code == 400


def test_an_unusable_pattern_is_a_configuration_error() -> None:
    with pytest.raises(ValueError, match="cors_origin_regex"):
        _app(cors_origin_regex="https://[unclosed").cors_origin_regex_value
