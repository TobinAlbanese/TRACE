"""AnalystNote model — human analyst notes linked to documents."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import ConfidenceLevel, NoteType, postgres_enum

if TYPE_CHECKING:
    from app.models.document import Document


class AnalystNote(Base, TimestampMixin):
    """Human-authored analyst note connected to a document."""

    __tablename__ = "analyst_notes"
    __table_args__ = (Index("ix_analyst_notes_document_id", "document_id"),)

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
    title: Mapped[str | None] = mapped_column(String(500))
    body: Mapped[str] = mapped_column(Text, nullable=False)
    note_type: Mapped[NoteType] = mapped_column(
        postgres_enum(NoteType, "note_type"),
        nullable=False,
    )
    confidence: Mapped[ConfidenceLevel | None] = mapped_column(
        postgres_enum(ConfidenceLevel, "confidence_level"),
    )

    document: Mapped[Document] = relationship(back_populates="analyst_notes")
