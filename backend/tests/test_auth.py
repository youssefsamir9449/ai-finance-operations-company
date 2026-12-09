from __future__ import annotations

from sqlalchemy import select

from app.modules.identity.models import User


def test_login_returns_bearer_token(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "founder@test.local", "password": "test-founder-password"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["principal"]["user_type"] == "founder"
    assert body["principal"]["corporate_scope"] is True
    assert len(body["principal"]["permissions"]) == 40


def test_login_rejects_wrong_password(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "founder@test.local", "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_login_rejects_unknown_user(client):
    response = client.post(
        "/api/v1/auth/login", json={"email": "nobody@test.local", "password": "whatever-123"}
    )
    assert response.status_code == 401


def test_me_requires_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_rejects_garbage_token(client):
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-token"})
    assert response.status_code == 401


def test_me_returns_principal(client, founder_headers):
    response = client.get("/api/v1/auth/me", headers=founder_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "founder@test.local"
    assert body["corporate_scope"] is True
    assert "agent:restricted_action" in body["permissions"]


def test_oauth2_form_flow(client):
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "founder@test.local", "password": "test-founder-password"},
    )
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_password_is_hashed_not_stored_plain(admin_session):
    user = admin_session.execute(
        select(User).where(User.email == "founder@test.local")
    ).scalar_one()
    assert user.password_hash.startswith("$2b$")
    assert "test-founder-password" not in user.password_hash
