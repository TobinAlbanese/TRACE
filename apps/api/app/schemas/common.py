"""Shared Pydantic schema utilities."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ORMSchema(BaseModel):
    """Base schema with ORM mode enabled."""

    model_config = ConfigDict(from_attributes=True)


class TimestampSchema(ORMSchema):
    """Read schema mixin for timestamp fields."""

    created_at: datetime
    updated_at: datetime


class UUIDSchema(ORMSchema):
    """Read schema mixin for UUID primary key."""

    id: UUID
