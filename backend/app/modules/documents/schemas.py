from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class DocumentCreate(BaseModel):
    document_code: str | None = Field(default=None, max_length=100)
    document_type: str | None = Field(default=None, max_length=100)
    file_name: str | None = Field(default=None, max_length=255)
    mime_type: str | None = Field(default=None, max_length=100)
    file_size: int | None = Field(default=None, ge=0)
    storage_key: str | None = None
    checksum_sha256: str | None = Field(default=None, max_length=64)
    classification: str | None = Field(default=None, max_length=50)


class DocumentOut(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID | None
    entity_id: uuid.UUID | None
    document_code: str | None
    document_type: str | None
    file_name: str | None
    mime_type: str | None
    file_size: int | None
    storage_key: str | None
    checksum_sha256: str | None
    classification: str | None
    processing_status: str | None
    received_at: datetime | None

    model_config = {"from_attributes": True}


class DocumentVersionCreate(BaseModel):
    storage_key: str | None = None
    checksum_sha256: str | None = Field(default=None, max_length=64)


class DocumentVersionOut(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID | None
    version_number: int | None
    storage_key: str | None
    checksum_sha256: str | None
    created_at: datetime | None
    created_by: uuid.UUID | None

    model_config = {"from_attributes": True}


class ExtractionCreate(BaseModel):
    agent_run_id: uuid.UUID | None = None
    extraction_model: str | None = Field(default=None, max_length=100)
    extracted_fields: dict | None = None
    confidence_summary: dict | None = None
    validation_status: str = Field(default="pending", max_length=30)


class ExtractionOut(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID | None
    agent_run_id: uuid.UUID | None
    extraction_model: str | None
    extracted_fields: dict | None
    confidence_summary: dict | None
    validation_status: str | None
    created_at: datetime | None

    model_config = {"from_attributes": True}


class DocumentUploadInit(BaseModel):
    """Start a secure upload: the metadata now, the bytes through the ticket."""

    client_id: uuid.UUID
    file_name: str = Field(min_length=1, max_length=255)
    mime_type: str | None = Field(default=None, max_length=100)
    file_size: int | None = Field(default=None, ge=0)
    document_code: str | None = Field(default=None, max_length=100)
    document_type: str | None = Field(default=None, max_length=100)
    classification: str | None = Field(default=None, max_length=50)
    checksum_sha256: str | None = Field(default=None, max_length=64)


class AccessTicket(BaseModel):
    url: str
    method: str
    purpose: str
    expires_at: datetime


class DocumentUploadOut(BaseModel):
    document: DocumentOut
    upload: AccessTicket


class ContentStored(BaseModel):
    document_id: uuid.UUID
    file_size: int
    checksum_sha256: str
    version_number: int | None


class ExtractionRequest(BaseModel):
    extraction_model: str | None = Field(default=None, max_length=100)


class ExtractionValidation(BaseModel):
    decision: str = Field(pattern="^(validated|rejected)$")
    extraction_id: uuid.UUID | None = None
    reason: str | None = Field(default=None, max_length=1000)


class DocumentValidationOut(BaseModel):
    document_id: uuid.UUID
    processing_status: str | None
    extraction: ExtractionOut
