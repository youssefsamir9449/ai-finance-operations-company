"""Documents: the record of a file, its versions and its extractions.

DBI-001 Part 10. A document belongs to one client; a version or an extraction
always belongs to the document of the same client, which the composite key in
migration 0019 enforces in the database.
"""
from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import apply_scope, get_db
from app.core.deps import effective_tenant_filter, ensure_tenant_access, require
from app.core.exceptions import Conflict, NotFound, RuleViolation, Unauthorized, ValidationFailure
from app.modules.audit import service as audit
from app.modules.clients.policy import ensure_client_may_hold_business_data
from app.modules.clients.models import Client
from app.modules.documents import scanning, uploads
from app.modules.documents.models import Document, DocumentExtraction, DocumentVersion
from app.modules.documents.schemas import (
    AccessTicket,
    ContentStored,
    DocumentCreate,
    DocumentOut,
    DocumentUploadInit,
    DocumentUploadOut,
    DocumentValidationOut,
    DocumentVersionCreate,
    DocumentVersionOut,
    ExtractionCreate,
    ExtractionOut,
    ExtractionRequest,
    ExtractionValidation,
)
from app.modules.identity.provider import Principal

router = APIRouter(tags=["document"])


def _client(db: Session, client_id: uuid.UUID, principal: Principal) -> Client:
    client = db.get(Client, client_id)
    if client is None:
        raise NotFound("client not found")
    ensure_tenant_access(principal, client_id)
    return client


def _document(db: Session, document_id: uuid.UUID, principal: Principal) -> Document:
    document = db.get(Document, document_id)
    if document is None:
        raise NotFound("document not found")
    ensure_tenant_access(principal, document.client_id)
    return document


@router.get("/clients/{client_id}/documents", response_model=list[DocumentOut])
def list_documents(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:read")),
) -> list[Document]:
    _client(db, client_id, principal)
    return list(
        db.execute(
            select(Document).where(Document.client_id == client_id).order_by(Document.received_at)
        ).scalars()
    )


@router.post("/clients/{client_id}/documents", response_model=DocumentOut, status_code=201)
def register_document(
    client_id: uuid.UUID,
    payload: DocumentCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:controlled_write")),
) -> Document:
    _client(db, client_id, principal)
    document = Document(
        client_id=client_id,
        processing_status="received",
        received_at=datetime.now(timezone.utc),
        **payload.model_dump(),
    )
    db.add(document)
    db.flush()
    audit.record(
        db,
        event_type="document.registered",
        entity_type="document",
        entity_id=document.id,
        tenant_id=client_id,
        actor_user_id=principal.user_id,
        summary=f"document {document.file_name or document.id} registered",
    )
    return document


@router.get("/documents/{document_id}/versions", response_model=list[DocumentVersionOut])
def list_versions(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:read")),
) -> list[DocumentVersion]:
    _document(db, document_id, principal)
    return list(
        db.execute(
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document_id)
            .order_by(DocumentVersion.version_number)
        ).scalars()
    )


@router.post("/documents/{document_id}/versions", response_model=DocumentVersionOut, status_code=201)
def add_version(
    document_id: uuid.UUID,
    payload: DocumentVersionCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:controlled_write")),
) -> DocumentVersion:
    document = _document(db, document_id, principal)
    current = db.execute(
        select(func.max(DocumentVersion.version_number)).where(
            DocumentVersion.document_id == document_id
        )
    ).scalar()
    version = DocumentVersion(
        client_id=document.client_id,
        document_id=document_id,
        version_number=(current or 0) + 1,
        storage_key=payload.storage_key,
        checksum_sha256=payload.checksum_sha256,
        created_at=datetime.now(timezone.utc),
        created_by=principal.user_id,
    )
    db.add(version)
    db.flush()
    audit.record(
        db,
        event_type="document.version_added",
        entity_type="document",
        entity_id=document_id,
        tenant_id=document.client_id,
        actor_user_id=principal.user_id,
        summary=f"document version {version.version_number} added",
    )
    return version


@router.get("/documents/{document_id}/extractions", response_model=list[ExtractionOut])
def list_extractions(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:read")),
) -> list[DocumentExtraction]:
    _document(db, document_id, principal)
    return list(
        db.execute(
            select(DocumentExtraction)
            .where(DocumentExtraction.document_id == document_id)
            .order_by(DocumentExtraction.created_at)
        ).scalars()
    )


@router.post("/documents/{document_id}/extractions", response_model=ExtractionOut, status_code=201)
def record_extraction(
    document_id: uuid.UUID,
    payload: ExtractionCreate,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:controlled_write")),
) -> DocumentExtraction:
    document = _document(db, document_id, principal)
    extraction = DocumentExtraction(
        client_id=document.client_id,
        document_id=document_id,
        created_at=datetime.now(timezone.utc),
        **payload.model_dump(),
    )
    db.add(extraction)
    db.flush()
    audit.record(
        db,
        event_type="document.extracted",
        entity_type="document",
        entity_id=document_id,
        tenant_id=document.client_id,
        actor_user_id=principal.user_id,
        summary=f"extraction recorded as {extraction.validation_status}",
    )
    return extraction


# ---------------------------------------------------------------------------
# TIS-001 Part 6.10: the document verbs
# ---------------------------------------------------------------------------


@router.get("/documents", response_model=list[DocumentOut])
def list_all_documents(
    client_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:read")),
) -> list[Document]:
    """List the documents the caller may see, across clients for a corporate caller."""
    statement = select(Document).order_by(Document.received_at)
    if client_id is not None:
        ensure_tenant_access(principal, client_id)
        statement = statement.where(Document.client_id == client_id)
    else:
        tenant = effective_tenant_filter(principal)
        if tenant is not None:
            statement = statement.where(Document.client_id == tenant)
    return list(db.execute(statement).scalars())


@router.post("/documents/upload", response_model=DocumentUploadOut, status_code=201)
def initiate_upload(
    payload: DocumentUploadInit,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:prepare")),
) -> DocumentUploadOut:
    """Initiate a secure upload.

    The metadata is recorded now and the document waits in ``awaiting_upload``.
    The bytes go to the returned short-lived ticket, never through a shared
    bucket path, and the document only leaves that state when they arrive.
    """
    _client(db, payload.client_id, principal)
    # The client-data rule applies to what hangs off a client, not only to the
    # client record itself.
    ensure_client_may_hold_business_data(db, payload.client_id, what="a document")
    document = Document(
        client_id=payload.client_id,
        document_code=payload.document_code,
        document_type=payload.document_type,
        file_name=payload.file_name,
        mime_type=payload.mime_type,
        file_size=payload.file_size,
        checksum_sha256=payload.checksum_sha256,
        classification=payload.classification,
        processing_status="awaiting_upload",
        received_at=datetime.now(timezone.utc),
    )
    db.add(document)
    db.flush()
    token, expires = uploads.mint(uploads.UPLOAD, document.id, payload.client_id)
    audit.record(
        db,
        event_type="document.upload_initiated",
        entity_type="document",
        entity_id=document.id,
        tenant_id=payload.client_id,
        actor_user_id=principal.user_id,
        summary=f"upload initiated for {payload.file_name}",
        payload={"expires_at": expires.isoformat()},
    )
    return DocumentUploadOut(
        document=DocumentOut.model_validate(document),
        upload=AccessTicket(
            url=uploads.url_for(uploads.UPLOAD, document.id, token),
            method="PUT",
            purpose=uploads.UPLOAD,
            expires_at=expires,
        ),
    )


@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:read")),
) -> Document:
    return _document(db, document_id, principal)


@router.put("/documents/{document_id}/content", response_model=ContentStored)
async def upload_content(
    document_id: uuid.UUID,
    request: Request,
    token: str = Query(min_length=1),
    db: Session = Depends(get_db),
) -> ContentStored:
    """Receive the bytes for an initiated upload. The ticket is the authority."""
    # The ticket names the tenant; the session is scoped to it before the read,
    # so row level security still decides whether the row is visible at all.
    _, ticket_client, _ = uploads.parse(token)
    apply_scope(db, ticket_client, False)
    document = db.get(Document, document_id)
    if document is None or document.client_id is None:
        raise NotFound("document not found")
    uploads.verify(token, uploads.UPLOAD, document_id, document.client_id)

    body = await request.body()
    if not body:
        raise ValidationFailure("the upload was empty")
    if len(body) > settings.document_max_upload_bytes:
        raise ValidationFailure(
            "the upload exceeds the size limit",
            details={"limit_bytes": settings.document_max_upload_bytes},
        )
    digest = hashlib.sha256(body).hexdigest()
    if document.checksum_sha256 is not None and digest != document.checksum_sha256:
        raise ValidationFailure(
            "the uploaded content does not match the checksum given when the upload was started",
            details={"expected": document.checksum_sha256, "received": digest},
        )

    key, stored_digest = uploads.write_content(document.client_id, document_id, body)
    document.storage_key = key
    document.checksum_sha256 = stored_digest
    document.file_size = len(body)
    # Bytes landed but are not trusted yet: scan before anything reads them.
    document.processing_status = scanning.PENDING

    current = db.execute(
        select(func.max(DocumentVersion.version_number)).where(
            DocumentVersion.document_id == document_id
        )
    ).scalar()
    version = DocumentVersion(
        client_id=document.client_id,
        document_id=document_id,
        version_number=(current or 0) + 1,
        storage_key=key,
        checksum_sha256=stored_digest,
        created_at=datetime.now(timezone.utc),
    )
    db.add(version)
    db.flush()
    audit.record(
        db,
        event_type="document.content_stored",
        entity_type="document",
        entity_id=document_id,
        tenant_id=document.client_id,
        summary=f"{len(body)} bytes stored as version {version.version_number}",
        payload={"checksum_sha256": stored_digest},
    )
    return ContentStored(
        document_id=document_id,
        file_size=len(body),
        checksum_sha256=stored_digest,
        version_number=version.version_number,
    )


@router.post("/documents/{document_id}/download-url", response_model=AccessTicket)
def create_download_url(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:read")),
) -> AccessTicket:
    """Mint a short-lived link. The URL is the only way content leaves the backend."""
    document = _document(db, document_id, principal)
    if document.storage_key is None:
        raise RuleViolation("this document has no stored content to download")
    token, expires = uploads.mint(uploads.DOWNLOAD, document.id, document.client_id)
    audit.record(
        db,
        event_type="document.download_url_issued",
        entity_type="document",
        entity_id=document.id,
        tenant_id=document.client_id,
        actor_user_id=principal.user_id,
        summary="short-lived download link issued",
        payload={"expires_at": expires.isoformat()},
    )
    return AccessTicket(
        url=uploads.url_for(uploads.DOWNLOAD, document.id, token),
        method="GET",
        purpose=uploads.DOWNLOAD,
        expires_at=expires,
    )


@router.get("/documents/{document_id}/content")
def download_content(
    document_id: uuid.UUID,
    token: str = Query(min_length=1),
    db: Session = Depends(get_db),
) -> Response:
    """Stream the stored content behind a download ticket."""
    _, ticket_client, _ = uploads.parse(token)
    apply_scope(db, ticket_client, False)
    document = db.get(Document, document_id)
    if document is None or document.client_id is None:
        raise NotFound("document not found")
    uploads.verify(token, uploads.DOWNLOAD, document_id, document.client_id)
    data = uploads.read_content(document.client_id, document_id)
    return Response(
        content=data,
        media_type=document.mime_type or "application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{document.file_name or document_id}"',
            "Cache-Control": "no-store",
        },
    )


@router.post("/documents/{document_id}/scan", response_model=DocumentOut)
def scan_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:controlled_write")),
) -> Document:
    """Run the malware scan on a stored file: pending_scan -> clean | quarantined.

    Fail-closed: with no scanner provisioned the file stays pending_scan and the
    call returns 503. A quarantined file is kept, never deleted, and is refused
    everywhere content is processed.
    """
    document = _document(db, document_id, principal)
    if document.storage_key is None:
        raise RuleViolation("there is no stored content to scan; upload the file first")
    if document.processing_status == scanning.QUARANTINED:
        raise Conflict("the file is quarantined; a new clean upload is required")

    content = uploads.read_content(document.client_id, document_id)
    result = scanning.run_scan(content)
    document.processing_status = result.verdict
    db.flush()
    audit.record(
        db,
        event_type="document.scanned",
        entity_type="document",
        entity_id=document_id,
        tenant_id=document.client_id,
        actor_user_id=principal.user_id,
        summary=f"scan verdict {result.verdict}",
        payload={"engine": result.engine, "signature": result.signature},
    )
    return document


@router.post("/documents/{document_id}/extract", response_model=ExtractionOut, status_code=201)
def request_extraction(
    document_id: uuid.UUID,
    payload: ExtractionRequest | None = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:controlled_write")),
) -> DocumentExtraction:
    """Queue extraction for a document that has content.

    The request is recorded as a pending extraction. The extraction itself is a
    model call, and the model key is not provisioned, so nothing is extracted
    here; the row is the queued request the runtime picks up.
    """
    document = _document(db, document_id, principal)
    if document.storage_key is None:
        raise RuleViolation("there is no stored content to extract; upload the file first")
    pending = db.execute(
        select(DocumentExtraction).where(
            DocumentExtraction.document_id == document_id,
            DocumentExtraction.validation_status == "pending",
        )
    ).scalars().first()
    if pending is not None:
        raise Conflict("an extraction is already pending for this document")
    if document.processing_status != scanning.CLEAN:
        raise RuleViolation(
            "only a scanned-clean file can be processed; this one is "
            f"{document.processing_status}",
            details={"processing_status": document.processing_status,
                     "required": scanning.CLEAN},
        )

    extraction = DocumentExtraction(
        client_id=document.client_id,
        document_id=document_id,
        extraction_model=payload.extraction_model if payload else None,
        validation_status="pending",
        created_at=datetime.now(timezone.utc),
    )
    document.processing_status = "extraction_requested"
    db.add(extraction)
    db.flush()
    audit.record(
        db,
        event_type="document.extraction_requested",
        entity_type="document",
        entity_id=document_id,
        tenant_id=document.client_id,
        actor_user_id=principal.user_id,
        summary="extraction requested",
        payload={"extraction_id": str(extraction.id)},
    )
    return extraction


@router.post("/documents/{document_id}/validate", response_model=DocumentValidationOut)
def validate_extraction(
    document_id: uuid.UUID,
    payload: ExtractionValidation,
    db: Session = Depends(get_db),
    principal: Principal = Depends(require("document:controlled_write")),
) -> DocumentValidationOut:
    """Record the human decision on an extraction: validated or rejected."""
    document = _document(db, document_id, principal)
    if payload.extraction_id is not None:
        extraction = db.get(DocumentExtraction, payload.extraction_id)
        if extraction is None or extraction.document_id != document_id:
            raise NotFound("extraction not found")
    else:
        extraction = db.execute(
            select(DocumentExtraction)
            .where(DocumentExtraction.document_id == document_id)
            .order_by(DocumentExtraction.created_at.desc())
        ).scalars().first()
        if extraction is None:
            raise RuleViolation("there is no extraction to validate")

    if extraction.validation_status != "pending":
        raise Conflict(
            f"this extraction is already {extraction.validation_status}",
            details={"validation_status": extraction.validation_status},
        )

    extraction.validation_status = payload.decision
    document.processing_status = (
        "validated" if payload.decision == "validated" else "extraction_rejected"
    )
    db.flush()
    audit.record(
        db,
        event_type=f"document.extraction_{payload.decision}",
        entity_type="document",
        entity_id=document_id,
        tenant_id=document.client_id,
        actor_user_id=principal.user_id,
        summary=f"extraction {payload.decision}",
        payload={"extraction_id": str(extraction.id), "reason": payload.reason},
    )
    return DocumentValidationOut(
        document_id=document_id,
        processing_status=document.processing_status,
        extraction=ExtractionOut.model_validate(extraction),
    )
