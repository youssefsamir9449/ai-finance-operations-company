"""Short-lived authorized access URLs for document content.

TIS-001 Part 6.10 requires that document download use short-lived authorized
access URLs or secure backend streaming, never a bare path or an open bucket.
Both halves live here:

* a signed, expiring ticket that names one document, one tenant and one purpose
  (``upload`` or ``download``), so a URL cannot be replayed for another file or
  reused after it expires;
* the local store the content is written to, behind the API. The real object
  store (Backblaze B2, per the Founder's backup decision) is not provisioned, so
  the store is a filesystem path from configuration and the swap is a
  configuration change, not a code change.
"""
from __future__ import annotations

import hashlib
import hmac
import pathlib
import uuid
from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.core.exceptions import Unauthorized

UPLOAD = "upload"
DOWNLOAD = "download"


def _secret() -> bytes:
    return settings.jwt_secret.encode("utf-8")


def _sign(purpose: str, document_id: uuid.UUID, client_id: uuid.UUID, expires_at: int) -> str:
    material = f"{purpose}:{document_id}:{client_id}:{expires_at}".encode("utf-8")
    return hmac.new(_secret(), material, hashlib.sha256).hexdigest()


def mint(purpose: str, document_id: uuid.UUID, client_id: uuid.UUID) -> tuple[str, datetime]:
    """A ticket for one document, valid for the configured number of minutes.

    The tenant is carried in the ticket so the content endpoints can put the
    database session into that tenant's row level security scope before they
    read anything. The signature covers the tenant, so a rewritten tenant does
    not verify.
    """
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.document_url_ttl_minutes)
    stamp = int(expires.timestamp())
    return f"{stamp}.{client_id}.{_sign(purpose, document_id, client_id, stamp)}", expires


def parse(token: str) -> tuple[int, uuid.UUID, str]:
    """Split a ticket, or refuse it. Nothing in it is trusted until it verifies."""
    stamp, _, rest = token.partition(".")
    client_part, _, signature = rest.partition(".")
    if not stamp.isdigit() or not client_part or not signature:
        raise Unauthorized("this access link is not valid")
    try:
        client_id = uuid.UUID(client_part)
    except ValueError:
        raise Unauthorized("this access link is not valid") from None
    return int(stamp), client_id, signature


def verify(token: str, purpose: str, document_id: uuid.UUID, client_id: uuid.UUID) -> None:
    """Refuse a ticket that is malformed, expired, or minted for another use."""
    stamp, ticket_client, signature = parse(token)
    if ticket_client != client_id:
        raise Unauthorized("this access link is not valid for this document")
    if stamp <= int(datetime.now(timezone.utc).timestamp()):
        raise Unauthorized("this access link has expired")
    expected = _sign(purpose, document_id, client_id, stamp)
    if not hmac.compare_digest(expected, signature):
        raise Unauthorized("this access link is not valid for this document")


def url_for(purpose: str, document_id: uuid.UUID, token: str) -> str:
    return f"{settings.api_prefix}/documents/{document_id}/content?token={token}&purpose={purpose}"


def store_root() -> pathlib.Path:
    return pathlib.Path(settings.document_storage_path)


def content_path(client_id: uuid.UUID, document_id: uuid.UUID) -> pathlib.Path:
    return store_root() / str(client_id) / str(document_id) / "content"


def storage_key(client_id: uuid.UUID, document_id: uuid.UUID) -> str:
    return f"local://{client_id}/{document_id}/content"


def write_content(client_id: uuid.UUID, document_id: uuid.UUID, data: bytes) -> tuple[str, str]:
    """Store the bytes and return the storage key and the sha256 of what landed."""
    path = content_path(client_id, document_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return storage_key(client_id, document_id), hashlib.sha256(data).hexdigest()


def read_content(client_id: uuid.UUID, document_id: uuid.UUID) -> bytes:
    path = content_path(client_id, document_id)
    if not path.exists():
        raise Unauthorized("no content is stored for this document")
    return path.read_bytes()
