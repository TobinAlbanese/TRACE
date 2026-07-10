"""Pydantic schemas for metadata suggestion responses."""

from uuid import UUID

from pydantic import Field

from app.schemas.common import ORMSchema


class MetadataSuggestionItem(ORMSchema):
    """One suggested metadata value."""

    value: str
    confidence: str
    reason: str


class TagSuggestionRead(ORMSchema):
    """One suggested descriptive tag."""

    name: str
    confidence: str
    reason: str


class MetadataSuggestionRead(ORMSchema):
    """Suggested metadata and tags for one document."""

    title: MetadataSuggestionItem | None = None
    language: MetadataSuggestionItem | None = None
    publication_date: MetadataSuggestionItem | None = None
    source_name: MetadataSuggestionItem | None = None
    country: MetadataSuggestionItem | None = None
    region: MetadataSuggestionItem | None = None
    document_type: MetadataSuggestionItem | None = None
    tags: list[TagSuggestionRead] = Field(default_factory=list)


class MetadataSuggestionResponse(ORMSchema):
    """Response from document metadata suggestion endpoint."""

    document_id: UUID
    suggestions: MetadataSuggestionRead
    persisted_tags: list[str] = Field(default_factory=list)
