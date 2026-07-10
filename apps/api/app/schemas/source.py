"""Pydantic schemas for Source."""

from uuid import UUID

from pydantic import Field, HttpUrl

from app.models.enums import SourceType
from app.schemas.common import ORMSchema, TimestampSchema, UUIDSchema


class SourceBase(ORMSchema):
    name: str = Field(..., min_length=1, max_length=255)
    source_type: SourceType
    homepage_url: HttpUrl | None = None
    description: str | None = None
    country: str | None = Field(None, max_length=100)
    region: str | None = Field(None, max_length=100)
    language: str | None = Field(None, max_length=10)
    reliability_score: int | None = Field(None, ge=1, le=5)
    notes: str | None = None


class SourceCreate(SourceBase):
    pass


class SourceUpdate(ORMSchema):
    name: str | None = Field(None, min_length=1, max_length=255)
    source_type: SourceType | None = None
    homepage_url: HttpUrl | None = None
    description: str | None = None
    country: str | None = Field(None, max_length=100)
    region: str | None = Field(None, max_length=100)
    language: str | None = Field(None, max_length=10)
    reliability_score: int | None = Field(None, ge=1, le=5)
    notes: str | None = None


class SourceRead(UUIDSchema, TimestampSchema, SourceBase):
    id: UUID
