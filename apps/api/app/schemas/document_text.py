"""Pydantic schemas for DocumentText."""

from uuid import UUID

from pydantic import Field

from app.models.enums import ExtractionMethod
from app.schemas.common import ORMSchema, TimestampSchema, UUIDSchema


class DocumentTextBase(ORMSchema):
    document_id: UUID
    full_text: str | None = None
    cleaned_text: str | None = None
    text_length: int | None = Field(None, ge=0)
    language_detected: str | None = Field(None, max_length=10)
    extraction_method: ExtractionMethod | None = None


class DocumentTextCreate(DocumentTextBase):
    pass


class DocumentTextUpdate(ORMSchema):
    full_text: str | None = None
    cleaned_text: str | None = None
    text_length: int | None = Field(None, ge=0)
    language_detected: str | None = Field(None, max_length=10)
    extraction_method: ExtractionMethod | None = None


class DocumentTextRead(UUIDSchema, TimestampSchema, DocumentTextBase):
    id: UUID
