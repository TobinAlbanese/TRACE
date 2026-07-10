"""ProcessingLog model — audit trail for document processing steps."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ProcessingLogStatus, postgres_enum

if TYPE_CHECKING:
    from app.models.document import Document


class ProcessingLog(Base):
    """Tracks processing steps and errors for a document."""

    __tablename__ = "processing_logs"
    __table_args__ = (
        Index("ix_processing_logs_document_id", "document_id"),
        Index("ix_processing_logs_step_name", "step_name"),
        Index("ix_processing_logs_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    step_name: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[ProcessingLogStatus] = mapped_column(
        postgres_enum(ProcessingLogStatus, "processing_log_status"),
        nullable=False,
    )
    message: Mapped[str | None] = mapped_column(Text)
    error_details: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    document: Mapped[Document] = relationship(back_populates="processing_logs")
