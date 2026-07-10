"""Pydantic schemas for AnalystNote."""

from uuid import UUID

from pydantic import Field

from app.models.enums import ConfidenceLevel, NoteType
from app.schemas.common import ORMSchema, TimestampSchema, UUIDSchema


class AnalystNoteBase(ORMSchema):
    document_id: UUID
    title: str | None = Field(None, max_length=500)
    body: str = Field(..., min_length=1)
    note_type: NoteType
    confidence: ConfidenceLevel | None = None


class AnalystNoteCreate(AnalystNoteBase):
    pass


class AnalystNoteCreateForDocument(ORMSchema):
    """Create payload for notes nested under a document route."""

    title: str | None = Field(None, max_length=500)
    body: str = Field(..., min_length=1)
    note_type: NoteType
    confidence: ConfidenceLevel | None = None


class AnalystNoteUpdate(ORMSchema):
    title: str | None = Field(None, max_length=500)
    body: str | None = Field(None, min_length=1)
    note_type: NoteType | None = None
    confidence: ConfidenceLevel | None = None


class AnalystNoteRead(UUIDSchema, TimestampSchema, AnalystNoteBase):
    id: UUID
