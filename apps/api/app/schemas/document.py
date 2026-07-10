"""Pydantic schemas for Document."""

from datetime import date, datetime
from uuid import UUID

from pydantic import Field, HttpUrl

from app.models.enums import DocumentType, ExtractionMethod, ProcessingStatus
from app.schemas.common import ORMSchema, TimestampSchema, UUIDSchema


class DocumentBase(ORMSchema):
    source_id: UUID
    title: str = Field(..., min_length=1, max_length=500)
    author: str | None = Field(None, max_length=500)
    publisher: str | None = Field(None, max_length=500)
    url: HttpUrl | None = None
    document_type: DocumentType
    publication_date: date | None = None
    collection_date: datetime
    language: str | None = Field(None, max_length=10)
    country: str | None = Field(None, max_length=100)
    region: str | None = Field(None, max_length=100)
    archive_path: str | None = Field(None, max_length=1024)
    original_filename: str | None = Field(None, max_length=500)
    content_hash_sha256: str = Field(..., min_length=64, max_length=64)
    file_size_bytes: int | None = Field(None, ge=0)
    mime_type: str | None = Field(None, max_length=255)
    processing_status: ProcessingStatus = ProcessingStatus.PENDING
    extraction_method: ExtractionMethod
    is_duplicate: bool = False
    duplicate_of_document_id: UUID | None = None


class DocumentCreate(DocumentBase):
    pass


class DocumentUpdate(ORMSchema):
    source_id: UUID | None = None
    title: str | None = Field(None, min_length=1, max_length=500)
    author: str | None = Field(None, max_length=500)
    publisher: str | None = Field(None, max_length=500)
    url: HttpUrl | None = None
    document_type: DocumentType | None = None
    publication_date: date | None = None
    collection_date: datetime | None = None
    language: str | None = Field(None, max_length=10)
    country: str | None = Field(None, max_length=100)
    region: str | None = Field(None, max_length=100)
    archive_path: str | None = Field(None, max_length=1024)
    original_filename: str | None = Field(None, max_length=500)
    file_size_bytes: int | None = Field(None, ge=0)
    mime_type: str | None = Field(None, max_length=255)
    processing_status: ProcessingStatus | None = None
    extraction_method: ExtractionMethod | None = None
    is_duplicate: bool | None = None
    duplicate_of_document_id: UUID | None = None


class DocumentRead(UUIDSchema, TimestampSchema, DocumentBase):
    id: UUID


class DocumentUploadResponse(ORMSchema):
    """Response returned by the manual document upload endpoint."""

    document_id: UUID
    title: str
    original_filename: str | None
    archive_path: str | None
    content_hash_sha256: str
    duplicate: bool
    duplicate_of_document_id: UUID | None
    processing_status: ProcessingStatus
    extracted_text_length: int
    source_id: UUID
    created_source_id: UUID | None
