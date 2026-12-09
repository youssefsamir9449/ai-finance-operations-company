"""Session content store: the bytes live outside the database.

Founder decision 2026-12-09, Part 11.6, option (b): session content never enters
Postgres. It is written to a separate encrypted store with a per-object key and a
lifecycle rule, and the database keeps a reference and nothing more. The thirty
days then hold for a database backup by construction, because the backup never
contained the content in the first place.

This module is the seam, not the store. No object store exists, no account, no
credential, and nothing here pretends otherwise: the only implementation shipped
is in-memory and marked tests-only, and it loses every object on restart.

Three verbs, and the store owns all three:

* :meth:`ContentStore.put` -- encrypt and write one turn's content, return the
  reference the database keeps.
* :meth:`ContentStore.get` -- read it back, for the session that owns it.
* :meth:`ContentStore.destroy` -- delete the object *and* destroy its key as one
  operation, which is what makes the thirty-day purge one act rather than two
  that can drift apart.

The lifecycle rule is a TTL on every object, and :meth:`ContentStore.sweep`
destroys whatever is past it. A store that the application never purges still
loses the content on its own clock.
"""
from __future__ import annotations

import os
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

OBJECT_TTL_DAYS = 30
KEY_BYTES = 32
NONCE_BYTES = 12
ALGORITHM = "AES-256-GCM"
PREFIX = "store:v1:"


class ContentUnavailable(Exception):
    """The object is gone, its key is gone, or it never belonged to this session."""


@dataclass(frozen=True)
class StoredObject:
    """One turn's content, as the store holds it.

    The key sits on the same record as the ciphertext, so removing the record is
    one act. A real store would keep the key in a separate key service, and its
    ``destroy`` would have to succeed in both places; that is a property of the
    provider, not of this interface.
    """

    reference: str
    session_id: uuid.UUID
    key: bytes
    nonce: bytes
    ciphertext: bytes
    created_at: datetime
    expires_at: datetime

    def __repr__(self) -> str:  # never print key material or the content
        return f"StoredObject(reference={self.reference!r}, session_id={self.session_id})"


class ContentStore(ABC):
    """Where session content lives. The only thing a provider swap changes."""

    @abstractmethod
    def put(self, session_id: uuid.UUID, text: str, *, now: datetime | None = None) -> str:
        """Encrypt and write one turn's content. Returns the reference to keep."""

    @abstractmethod
    def get(self, session_id: uuid.UUID, reference: str) -> str:
        """Read the content back for the session that owns it."""

    @abstractmethod
    def destroy(self, session_id: uuid.UUID, reference: str) -> bool:
        """Delete the object and destroy its key. Returns whether it was there."""

    @abstractmethod
    def sweep(self, *, now: datetime | None = None) -> int:
        """Apply the lifecycle rule. Returns how many objects it destroyed."""


class InMemoryContentStore(ContentStore):
    """In-memory objects and keys, for tests only.

    Deliberately not durable: every object and every key is lost when the process
    ends. That is exactly the crypto-erasure property, and exactly why this
    cannot be a development default or a production option.
    """

    def __init__(self, ttl_days: int = OBJECT_TTL_DAYS) -> None:
        self._objects: dict[str, StoredObject] = {}
        self._ttl = timedelta(days=ttl_days)

    def put(self, session_id: uuid.UUID, text: str, *, now: datetime | None = None) -> str:
        now = now or datetime.now(timezone.utc)
        reference = f"{PREFIX}{uuid.uuid4().hex}"
        key = AESGCM.generate_key(bit_length=KEY_BYTES * 8)
        nonce = os.urandom(NONCE_BYTES)
        sealed = AESGCM(key).encrypt(nonce, text.encode("utf-8"), self._aad(session_id, reference))
        self._objects[reference] = StoredObject(
            reference=reference,
            session_id=session_id,
            key=key,
            nonce=nonce,
            ciphertext=sealed,
            created_at=now,
            expires_at=now + self._ttl,
        )
        return reference

    def get(self, session_id: uuid.UUID, reference: str) -> str:
        stored = self._objects.get(reference)
        # The session check comes first: a reference lifted from another session
        # reads as unavailable, which is also what a destroyed object looks like.
        if stored is None or stored.session_id != session_id:
            raise ContentUnavailable("this content is not available to this session")
        try:
            plaintext = AESGCM(stored.key).decrypt(
                stored.nonce, stored.ciphertext, self._aad(session_id, reference)
            )
        except InvalidTag:
            raise ContentUnavailable("the stored object did not authenticate") from None
        return plaintext.decode("utf-8")

    def destroy(self, session_id: uuid.UUID, reference: str) -> bool:
        stored = self._objects.get(reference)
        if stored is None or stored.session_id != session_id:
            return False
        # One act: the ciphertext and the key leave together.
        del self._objects[reference]
        return True

    def sweep(self, *, now: datetime | None = None) -> int:
        now = now or datetime.now(timezone.utc)
        expired = [ref for ref, obj in self._objects.items() if obj.expires_at <= now]
        for ref in expired:
            del self._objects[ref]
        return len(expired)

    @property
    def object_count(self) -> int:
        return len(self._objects)

    @staticmethod
    def _aad(session_id: uuid.UUID, reference: str) -> bytes:
        return f"{session_id}:{reference}".encode("utf-8")


_STORE: ContentStore | None = None
_STORE_BUILT = False


def get_content_store() -> ContentStore | None:
    """The process's store, built once, or None when no store is configured."""
    global _STORE, _STORE_BUILT
    if not _STORE_BUILT:
        _STORE = build_content_store()
        _STORE_BUILT = True
    return _STORE


def reset_content_store() -> None:
    """Forget the built store. For tests that change the configuration."""
    global _STORE, _STORE_BUILT
    _STORE = None
    _STORE_BUILT = False


def build_content_store(settings=None) -> ContentStore | None:
    """The store this deployment is configured for, or None when there is none.

    Off by default: no object store is provisioned, and this module must not
    quietly change where content is written before one exists.
    """
    if settings is None:
        from app.core.config import settings as configured

        settings = configured
    choice = getattr(settings, "session_content_store", "none") or "none"
    if choice == "none":
        return None
    if choice == "memory":
        return InMemoryContentStore()
    raise ValueError(f"unknown session content store: {choice}")
