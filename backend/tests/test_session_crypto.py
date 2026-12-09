"""The session encryption seam, and why crypto-erasure works.

Founder decision 2026-12-09: destroying a session's key has to make every copy of
its content unreadable, including copies in a database backup. These tests hold
the seam to the four verbs and to that property. They deliberately do not test a
provider that does not exist yet: the local one is here so the interface is
exercised, and a fake external provider proves the swap is a provider change.
"""
from __future__ import annotations

import uuid

import pytest

from app.modules.sessions.crypto import (
    DecryptionFailed,
    KeyUnavailable,
    LocalKeyProvider,
    SessionCipher,
    SessionKey,
    SessionKeyProvider,
    build_cipher,
)


def _cipher() -> SessionCipher:
    return SessionCipher(LocalKeyProvider())


def test_content_round_trips_through_its_own_session_key():
    cipher = _cipher()
    session = uuid.uuid4()
    token = cipher.encrypt(session, "bank fee of EGP 1,250.7500 on 2026-11-30")
    assert token.startswith("v1:AES-256-GCM:")
    assert "1,250.7500" not in token
    assert cipher.decrypt(session, token) == "bank fee of EGP 1,250.7500 on 2026-11-30"


def test_each_session_has_its_own_key():
    cipher = _cipher()
    one, two = uuid.uuid4(), uuid.uuid4()
    cipher.encrypt(one, "a")
    cipher.encrypt(two, "b")
    first = cipher.provider.get_key(one)
    second = cipher.provider.get_key(two)
    assert first is not None and second is not None
    assert first.key_id != second.key_id
    assert first.material != second.material


def test_a_ciphertext_cannot_be_moved_to_another_session():
    cipher = _cipher()
    mine, theirs = uuid.uuid4(), uuid.uuid4()
    token = cipher.encrypt(mine, "client A's bank balance")
    cipher.encrypt(theirs, "client B")
    with pytest.raises(DecryptionFailed):
        cipher.decrypt(theirs, token)


def test_destroying_the_key_makes_the_content_unreadable():
    """Crypto-erasure: the ciphertext may still exist anywhere; it is useless."""
    cipher = _cipher()
    session = uuid.uuid4()
    token = cipher.encrypt(session, "sensitive transcript")

    assert cipher.destroy_session_key(session) is True
    with pytest.raises(KeyUnavailable):
        cipher.decrypt(session, token)
    assert cipher.destroy_session_key(session) is False
    assert cipher.provider.get_key(session) is None


def test_the_key_material_never_appears_in_the_ciphertext_or_a_repr():
    cipher = _cipher()
    session = uuid.uuid4()
    token = cipher.encrypt(session, "x")
    key = cipher.provider.get_key(session)
    assert key is not None
    encoded = key.material.hex()
    assert encoded not in token
    assert encoded not in repr(key)
    assert "material=<hidden>" in repr(key)


def test_a_tampered_ciphertext_is_refused():
    cipher = _cipher()
    session = uuid.uuid4()
    token = cipher.encrypt(session, "pay 100")
    prefix, algorithm, key_id, nonce, sealed = token.split(":", 4)
    tampered = ":".join((prefix, algorithm, key_id, nonce, sealed[:-4] + "AAAA"))
    with pytest.raises(DecryptionFailed):
        cipher.decrypt(session, tampered)


class FakeKeyService(SessionKeyProvider):
    """Stands in for the external key service the founder will choose.

    It keeps keys somewhere the database does not, which is the whole point: the
    cipher never learns where.
    """

    def __init__(self) -> None:
        self.remote: dict[uuid.UUID, SessionKey] = {}
        self.destroyed: list[uuid.UUID] = []

    def get_or_create_key(self, session_id):
        if session_id not in self.remote:
            self.remote[session_id] = SessionKey(
                session_id=session_id, key_id=f"kms-{len(self.remote)}", material=b"k" * 32
            )
        return self.remote[session_id]

    def get_key(self, session_id):
        return self.remote.get(session_id)

    def destroy_key(self, session_id):
        self.destroyed.append(session_id)
        return self.remote.pop(session_id, None) is not None


def test_swapping_in_an_external_key_service_is_a_provider_change():
    service = FakeKeyService()
    cipher = SessionCipher(service)
    session = uuid.uuid4()

    token = cipher.encrypt(session, "content that must not survive its key")
    assert cipher.decrypt(session, token) == "content that must not survive its key"

    assert cipher.destroy_session_key(session) is True
    assert service.destroyed == [session]
    with pytest.raises(KeyUnavailable):
        cipher.decrypt(session, token)


def test_encryption_is_off_until_the_provider_is_chosen():
    class Off:
        session_key_provider = "none"

    assert build_cipher(Off()) is None

    class Local:
        session_key_provider = "local"

    assert isinstance(build_cipher(Local()), SessionCipher)

    class Unknown:
        session_key_provider = "someone-elses-kms"

    with pytest.raises(ValueError):
        build_cipher(Unknown())


def test_the_shipped_default_is_off():
    from app.core.config import settings

    assert settings.session_key_provider == "none"
    assert settings.session_content_encryption is False


def test_with_a_provider_the_database_holds_ciphertext_and_the_api_holds_text(
    client, founder_headers, admin_session, monkeypatch
):
    """Encrypt before write, decrypt on read, with the seam switched on."""
    from sqlalchemy import text

    from app.core.config import settings
    from app.modules.sessions import crypto

    monkeypatch.setattr(settings, "session_key_provider", "local", raising=False)
    crypto.reset_cipher()
    try:
        role = client.get("/api/v1/agents?q=FO-05", headers=founder_headers).json()[0]
        session_id = client.post(
            "/api/v1/agent-sessions", headers=founder_headers, json={"agent_role_id": role["id"]}
        ).json()["id"]
        created = client.post(
            f"/api/v1/agent-sessions/{session_id}/turns",
            headers=founder_headers,
            json={"speaker": "user", "content": "bank fee 1,250.7500 EGP"},
        )
        assert created.status_code == 201, created.text
        assert created.json()["content"] == "bank fee 1,250.7500 EGP"

        # The row on disk is ciphertext.
        from app.core.database import apply_scope

        apply_scope(admin_session, None, True)
        stored = admin_session.execute(
            text("SELECT content FROM core.agent_session_turns WHERE session_id = :s"),
            {"s": session_id},
        ).scalar_one()
        assert stored.startswith("v1:AES-256-GCM:")
        assert "1,250.7500" not in stored

        # Crypto-erasure: destroy the key and the stored row is worthless.
        cipher = crypto.get_cipher()
        assert cipher is not None
        assert cipher.destroy_session_key(uuid.UUID(session_id)) is True
        with pytest.raises(KeyUnavailable):
            cipher.decrypt(uuid.UUID(session_id), stored)
    finally:
        crypto.reset_cipher()
