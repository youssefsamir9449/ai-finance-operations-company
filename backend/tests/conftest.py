"""Test harness.

Runs against a real PostgreSQL server (bundled with the ``pgserver`` dev
dependency when none is installed), applies the Alembic migrations, seeds the
foundation, and serves the app as the unprivileged runtime role so row level
security is exercised rather than bypassed.
"""
from __future__ import annotations

import os
import pathlib
import tempfile
import uuid

import pytest

API_ROOT = pathlib.Path(__file__).resolve().parent.parent

# --- database up front: environment must exist before app modules import -----
_DATA_DIR = pathlib.Path(tempfile.mkdtemp(prefix="acos-test-pg-"))
_SOCKET = str(_DATA_DIR)

import pgserver  # noqa: E402

_SERVER = pgserver.get_server(_DATA_DIR, cleanup_mode=None)
_ADMIN_DSN = f"postgresql://postgres@/postgres?host={_SOCKET}"


def _psql(sql: str) -> None:
    _SERVER.psql(sql)


def _bootstrap_database() -> None:
    _psql(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='acos_owner') THEN
                CREATE ROLE acos_owner LOGIN PASSWORD 'acos_owner';
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='acos_app') THEN
                CREATE ROLE acos_app LOGIN PASSWORD 'acos_app'
                    NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
            END IF;
        END $$;
        """
    )
    _psql("DROP DATABASE IF EXISTS acos_test;")
    _psql("CREATE DATABASE acos_test OWNER acos_owner;")


_bootstrap_database()

os.environ.update(
    ENVIRONMENT="test",
    DATABASE_URL=f"postgresql+psycopg2://acos_app@/acos_test?host={_SOCKET}",
    DATABASE_ADMIN_URL=f"postgresql+psycopg2://acos_owner@/acos_test?host={_SOCKET}",
    JWT_SECRET="test-secret-value-not-used-in-production",
    AUTH_PROVIDER="local",
    BOOTSTRAP_FOUNDER_EMAIL="founder@test.local",
    BOOTSTRAP_FOUNDER_PASSWORD="test-founder-password",
    BOOTSTRAP_FOUNDER_NAME="Test Founder",
    ACCESS_TOKEN_TTL_MINUTES="30",
    # Document content is written under a scratch directory in tests.
    DOCUMENT_STORAGE_PATH=tempfile.mkdtemp(prefix="acos-test-docs-"),
    # The pinned major is 19; this sandbox only has 16, and the override is
    # allowed in development and test only.
    ALLOW_POSTGRES_VERSION_MISMATCH="true",
)

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import get_admin_engine, session_factory  # noqa: E402
from app.core.database import apply_scope  # noqa: E402
from app.main import app  # noqa: E402
from app.shared.seed.bootstrap import seed_all  # noqa: E402


def _migrate_and_seed() -> None:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "migrations"))
    command.upgrade(config, "head")
    with session_factory(get_admin_engine())() as session:
        apply_scope(session, None, True)
        seed_all(session)
        session.commit()


_migrate_and_seed()

# --- a skipped test has to be one we chose to skip ---------------------------
# The suite has exactly one legitimate skip: the live model call, which cannot
# run without an OPENAI_API_KEY in the process. Anything else that skips is a
# test that silently stopped checking something, so the session fails instead of
# reporting green.
_SKIPPED: list[str] = []
ALLOWED_SKIPS = tuple(
    entry.strip()
    for entry in os.environ.get("ACOS_ALLOWED_SKIPS", "tests/test_agent_runtime_live.py").split(",")
    if entry.strip()
)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):  # noqa: ARG001
    outcome = yield
    report = outcome.get_result()
    if report.skipped:
        _SKIPPED.append(item.nodeid)


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001
    unexpected = [
        nodeid for nodeid in _SKIPPED if not any(nodeid.startswith(ok) for ok in ALLOWED_SKIPS)
    ]
    if unexpected:
        print(
            "\nunexpected skip(s): "
            + ", ".join(unexpected)
            + "\nOnly these may skip: "
            + ", ".join(ALLOWED_SKIPS)
            + "\nSet ACOS_ALLOWED_SKIPS to allow another deliberately skipped test."
        )
        session.exitstatus = 1


class ApiResponse:
    """Test view of the TIS-001 Part 6.2 envelope.

    ``json()`` returns the payload of a successful response (``data``) and the
    whole envelope for a failed one, so a test can assert on ``error.code``.
    """

    def __init__(self, response) -> None:
        self._response = response

    @property
    def status_code(self) -> int:
        return self._response.status_code

    @property
    def text(self) -> str:
        return self._response.text

    @property
    def headers(self):
        return self._response.headers

    def json(self):
        body = self._response.json()
        if isinstance(body, dict) and "success" in body:
            return body["data"] if body.get("success") else body
        return body


class ApiClient:
    def __init__(self, client: TestClient) -> None:
        self._client = client

    def request(self, *args, **kwargs) -> ApiResponse:
        return ApiResponse(self._client.request(*args, **kwargs))

    def get(self, *args, **kwargs) -> ApiResponse:
        return ApiResponse(self._client.get(*args, **kwargs))

    def post(self, *args, **kwargs) -> ApiResponse:
        return ApiResponse(self._client.post(*args, **kwargs))

    def put(self, *args, **kwargs) -> ApiResponse:
        return ApiResponse(self._client.put(*args, **kwargs))

    def patch(self, *args, **kwargs) -> ApiResponse:
        return ApiResponse(self._client.patch(*args, **kwargs))

    def delete(self, *args, **kwargs) -> ApiResponse:
        return ApiResponse(self._client.delete(*args, **kwargs))


@pytest.fixture(scope="session")
def client() -> ApiClient:
    with TestClient(app) as test_client:
        yield ApiClient(test_client)


@pytest.fixture(scope="session")
def founder_token(client: TestClient) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "founder@test.local", "password": "test-founder-password"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture(scope="session")
def founder_headers(founder_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {founder_token}"}


@pytest.fixture()
def two_clients(client: TestClient, founder_headers: dict[str, str]) -> dict[str, str]:
    """Two isolated clients, each with one engagement."""
    suffix = uuid.uuid4().hex[:6]
    created: dict[str, str] = {}
    for label in ("a", "b"):
        response = client.post(
            "/api/v1/clients",
            headers=founder_headers,
            json={"client_code": f"CL-{label}-{suffix}", "legal_name": f"Client {label} {suffix}",
                  "data_classification": "synthetic"},
        )
        assert response.status_code == 201, response.text
        client_id = response.json()["id"]
        created[label] = client_id
        engagement = client.post(
            f"/api/v1/clients/{client_id}/engagements",
            headers=founder_headers,
            json={"name": f"Engagement {label}", "status": "active"},
        )
        assert engagement.status_code == 201, engagement.text
    return created


@pytest.fixture()
def client_user(client: TestClient, founder_headers: dict[str, str], two_clients) -> dict:
    """A portal user pinned to tenant A."""
    suffix = uuid.uuid4().hex[:6]
    email = f"cfo-{suffix}@client.test"
    password = "client-portal-password"
    response = client.post(
        "/api/v1/users",
        headers=founder_headers,
        json={
            "email": email,
            "display_name": "Portal User",
            "password": password,
            "tenant_id": two_clients["a"],
            "role_codes": ["client_owner"],
        },
    )
    assert response.status_code == 201, response.text
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return {
        "id": response.json()["id"],
        "email": email,
        "password": password,
        "token": login.json()["access_token"],
        "headers": {"Authorization": f"Bearer {login.json()['access_token']}"},
        "tenant_id": two_clients["a"],
    }


@pytest.fixture(scope="session")
def second_founder_headers(client, founder_headers) -> dict[str, str]:
    """A second founder: segregation of duties forbids deciding your own request."""
    suffix = uuid.uuid4().hex[:6]
    email = f"founder2-{suffix}@test.local"
    password = "second-founder-password"
    created = client.post(
        "/api/v1/users",
        headers=founder_headers,
        json={
            "email": email,
            "display_name": "Second Founder",
            "password": password,
            "is_founder": True,
            "role_codes": ["founder"],
        },
    )
    assert created.status_code == 201, created.text
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin_session():
    with session_factory(get_admin_engine())() as session:
        apply_scope(session, None, True)
        yield session


@pytest.fixture()
def db(admin_session):
    """Session with the corporate scope applied; commits clear it, so re-apply."""
    apply_scope(admin_session, None, True)
    yield admin_session
    apply_scope(admin_session, None, True)


@pytest.fixture(scope="module")
def seeded_agent_state(admin_session):
    """Put the seeded agent versions and permissions back after a module that approves them.

    The runtime tests approve a seeded version to exercise the loader, but other
    modules assert the seeded draft state (one draft version per role), so the
    state is snapshotted here and restored when the module finishes.
    """
    from sqlalchemy import select

    from app.modules.agents.models import AgentPermission, AgentVersion

    apply_scope(admin_session, None, True)
    versions = admin_session.execute(select(AgentVersion)).scalars().all()
    snapshot = {
        version.id: (version.status, version.approved_at, version.configuration, version.output_schema)
        for version in versions
    }
    permissions = {
        (row.agent_role_id, row.permission_code)
        for row in admin_session.execute(select(AgentPermission)).scalars().all()
    }
    yield
    apply_scope(admin_session, None, True)
    for version in admin_session.execute(select(AgentVersion)).scalars().all():
        if version.id in snapshot:
            status, approved_at, configuration, output_schema = snapshot[version.id]
            version.status = status
            version.approved_at = approved_at
            version.configuration = configuration
            version.output_schema = output_schema
    for row in admin_session.execute(select(AgentPermission)).scalars().all():
        if (row.agent_role_id, row.permission_code) not in permissions:
            admin_session.delete(row)
    admin_session.commit()
    apply_scope(admin_session, None, True)


@pytest.fixture(scope="session")
def runtime_engine():
    engine = create_engine(settings.database_url, future=True)
    yield engine
    engine.dispose()


def scoped_rows(engine, tenant_id: str | None, table: str) -> list:
    """Read a table as the runtime role under an explicit tenant scope."""
    with engine.connect() as connection:
        connection.execute(
            text("SELECT set_config('app.tenant_id', :t, true)"),
            {"t": str(tenant_id) if tenant_id else ""},
        )
        connection.execute(
            text("SELECT set_config('app.corporate_scope', :c, true)"),
            {"c": "off" if tenant_id else "on"},
        )
        return connection.execute(text(f"SELECT * FROM {table}")).fetchall()
