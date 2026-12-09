"""Documents: the record of a file, its versions and its extractions.

DBI-001 Part 10. A document belongs to one client; a version or an extraction
always belongs to the document of the same client, which the composite key in
migration 0019 enforces in the database.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import ensure_tenant_access, require
from app.core.exceptions import NotFound
from app.modules.audit import service as audit
from app.modules.clients.models import Client
from app.modules.documents.models import Document, DocumentExtraction, DocumentVersion
from app.modules.documents.schemas import (
    DocumentCreate,
    DocumentOut,
    DocumentVersionCreate,
    DocumentVersionOut,
    ExtractionCreate,
    ExtractionOut,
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
