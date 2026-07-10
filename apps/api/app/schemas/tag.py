"""Pydantic schemas for Tag."""

from uuid import UUID

from pydantic import Field

from app.schemas.common import ORMSchema, TimestampSchema, UUIDSchema


class TagBase(ORMSchema):
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None


class TagCreate(TagBase):
    pass


class TagUpdate(ORMSchema):
    name: str | None = Field(None, min_length=1, max_length=100)
    description: str | None = None


class TagRead(UUIDSchema, TimestampSchema, TagBase):
    id: UUID
