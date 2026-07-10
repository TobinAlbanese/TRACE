"""Pydantic schemas for ProcessingLog."""

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.models.enums import ProcessingLogStatus
from app.schemas.common import ORMSchema, UUIDSchema


class ProcessingLogBase(ORMSchema):
    document_id: UUID
    step_name: str = Field(..., min_length=1, max_length=100)
    status: ProcessingLogStatus
    message: str | None = None
    error_details: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class ProcessingLogCreate(ProcessingLogBase):
    pass


class ProcessingLogUpdate(ORMSchema):
    step_name: str | None = Field(None, min_length=1, max_length=100)
    status: ProcessingLogStatus | None = None
    message: str | None = None
    error_details: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class ProcessingLogRead(UUIDSchema, ProcessingLogBase):
    id: UUID
    created_at: datetime
