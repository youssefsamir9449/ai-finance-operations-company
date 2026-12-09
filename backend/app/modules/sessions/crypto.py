"""Session content encryption, and the key seam that makes erasure real.

Founder decision 2026-12-09, Part 11.6: the thirty-day rule has to hold for
backups too. Deleting rows is not enough, because a backup taken before the
deletion still holds them. What makes the guarantee real is a key that lives
outside the database the backup was taken from: destroy the key, and every copy
of that session's ciphertext becomes unreadable, wherever it sits.

This module is the seam, not the provider. Four verbs, and nothing else:

* :meth:`SessionKeyProvider.get_or_create_key` -- the key for a session.
* :meth:`SessionCipher.encrypt` -- content goes through it before it is written.
* :meth:`SessionCipher.decrypt` -- content comes back through it on read.
* :meth:`SessionKeyProvider.destroy_key` -- crypto-erasure for one session.

Both designs the founder is choosing between plug in here without a redesign:

* A key service (KMS or secrets store): the provider's ``get_or_create_key`` and
  ``destroy_key`` call the service, and the database keeps only the key reference.
* A separate encrypted store: the provider owns the key *and* the storage, and
  this module's encrypt/decrypt delegate to it while the database keeps metadata.

No provider is chosen here, nothing is provisioned, and no credential is read.
The only implementation shipped is an in-memory one for tests, and it says what it
is: it loses every key on restart, so it is not a development default and not a
production option. Encryption is off unless ``SESSION_CONTENT_ENCRYPTION`` says
otherwise, so the seam exists without changing how content is stored today.
"""
from __future__ import annotations

import base64
import os
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY_BYTES = 32
NONCE_BYTES = 12
ALGORITHM = "AES-256-GCM"
PREFIX = "v1"


class KeyUnavailable(Exception):
    """The session's key is gone. Its content is unreadable, by design."""


class DecryptionFailed(Exception):
    """The ciphertext does not belong to this session's key."""


@dataclass(frozen=True)
class SessionKey:
    """A key for one session, and the id a real provider would persist."""

    session_id: uuid.UUID
    key_id: str
    material: bytes

    def __repr__(self) -> str:  # never print key material
        return f"SessionKey(session_id={self.session_id}, key_id={self.key_id!r}, material=<hidden>)"


class SessionKeyProvider(ABC):
    """Where a session's key lives. The only thing a provider swap changes."""

    @abstractmethod
    def get_or_create_key(self, session_id: uuid.UUID) -> SessionKey:
        """The key for this session, created on first use."""

    @abstractmethod
    def get_key(self, session_id: uuid.UUID) -> SessionKey | None:
        """The key if it exists, without creating one."""

    @abstractmethod
    def destroy_key(self, session_id: uuid.UUID) -> bool:
        """Destroy the key for good. Returns whether a key was there."""


class LocalKeyProvider(SessionKeyProvider):
    """In-memory keys, for tests only.

    Deliberately not durable: every key is lost when the process ends, which is
    exactly the crypto-erasure property, and exactly why this cannot be a
    development default. A real provider holds the key somewhere the database
    backup does not reach.
    """

    def __init__(self) -> None:
        self._keys: dict[uuid.UUID, SessionKey] = {}

    def get_or_create_key(self, session_id: uuid.UUID) -> SessionKey:
        key = self._keys.get(session_id)
        if key is None:
            key = SessionKey(
                session_id=session_id,
                key_id=f"local-{uuid.uuid4()}",
                material=AESGCM.generate_key(bit_length=KEY_BYTES * 8),
            )
            self._keys[session_id] = key
        return key

    def get_key(self, session_id: uuid.UUID) -> SessionKey | None:
        return self._keys.get(session_id)

    def destroy_key(self, session_id: uuid.UUID) -> bool:
        return self._keys.pop(session_id, None) is not None


class SessionCipher:
    """AES-256-GCM over session content, one key per session."""

    def __init__(self, provider: SessionKeyProvider) -> None:
        self._provider = provider

    @property
    def provider(self) -> SessionKeyProvider:
        return self._provider

    def encrypt(self, session_id: uuid.UUID, plaintext: str) -> str:
        key = self._provider.get_or_create_key(session_id)
        nonce = os.urandom(NONCE_BYTES)
        # The session id is the associated data: a ciphertext lifted from one
        # session cannot be replayed into another.
        sealed = AESGCM(key.material).encrypt(
            nonce, plaintext.encode("utf-8"), str(session_id).encode("utf-8")
        )
        return ":".join(
            (PREFIX, ALGORITHM, key.key_id, _b64(nonce), _b64(sealed))
        )

    def decrypt(self, session_id: uuid.UUID, token: str) -> str:
        try:
            prefix, algorithm, key_id, nonce_b64, sealed_b64 = token.split(":", 4)
        except ValueError:
            raise DecryptionFailed("not a session ciphertext") from None
        if prefix != PREFIX or algorithm != ALGORITHM:
            raise DecryptionFailed(f"unsupported ciphertext: {prefix}/{algorithm}")

        key = self._provider.get_key(session_id)
        if key is None:
            raise KeyUnavailable(
                "this session's key was destroyed; its content cannot be read"
            )
        if key.key_id != key_id:
            raise DecryptionFailed("the ciphertext belongs to a different key")

        try:
            plaintext = AESGCM(key.material).decrypt(
                _unb64(nonce_b64), _unb64(sealed_b64), str(session_id).encode("utf-8")
            )
        except InvalidTag:
            raise DecryptionFailed("the ciphertext did not authenticate") from None
        return plaintext.decode("utf-8")

    def destroy_session_key(self, session_id: uuid.UUID) -> bool:
        """Crypto-erasure: every copy of this session's content becomes unreadable."""
        return self._provider.destroy_key(session_id)


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _unb64(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


_CIPHER: SessionCipher | None = None
_CIPHER_BUILT = False


def get_cipher() -> SessionCipher | None:
    """The process's cipher, built once.

    Built once because a provider may hold state in memory (the local one holds
    the keys themselves), and rebuilding it per call would lose them.
    """
    global _CIPHER, _CIPHER_BUILT
    if not _CIPHER_BUILT:
        _CIPHER = build_cipher()
        _CIPHER_BUILT = True
    return _CIPHER


def reset_cipher() -> None:
    """Forget the built cipher. For tests that change the configuration."""
    global _CIPHER, _CIPHER_BUILT
    _CIPHER = None
    _CIPHER_BUILT = False


def build_cipher(settings=None) -> SessionCipher | None:
    """The cipher this deployment is configured for, or None when encryption is off.

    Off by default: the provider decision is the founder's, and this module must
    not quietly change where content is stored before that decision is made.
    """
    if settings is None:
        from app.core.config import settings as configured

        settings = configured

    provider_name = getattr(settings, "session_key_provider", "none")
    if provider_name in ("", "none", None):
        return None
    if provider_name == "local":
        return SessionCipher(LocalKeyProvider())
    raise ValueError(f"unknown session key provider: {provider_name}")
