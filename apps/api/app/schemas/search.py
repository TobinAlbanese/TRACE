"""Pydantic schemas for search responses."""

from datetime import date, datetime
from uuid import UUID

from pydantic import Field

from app.models.enums import DocumentType, ProcessingStatus
from app.schemas.common import ORMSchema


class SearchResult(ORMSchema):
    """One document search result."""

    document_id: UUID
    title: str
    source_name: str | None = None
    publication_date: date | None = None
    collection_date: datetime | None = None
    document_type: DocumentType
    country: str | None = None
    region: str | None = None
    language: str | None = None
    tags: list[str] = Field(default_factory=list)
    snippet: str | None = None
    matched_fields: list[str] = Field(default_factory=list)
    score: float = 0.0
    processing_status: ProcessingStatus


class SearchResponse(ORMSchema):
    """Search response shape shared by OpenSearch and PostgreSQL fallback."""

    query: str
    total: int
    limit: int
    offset: int
    results: list[SearchResult]
    backend: str
    warning: str | None = None
