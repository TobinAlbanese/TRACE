"""DocumentText model — extracted text from archived documents."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import ExtractionMethod, postgres_enum

if TYPE_CHECKING:
    from app.models.document import Document


class DocumentText(Base, TimestampMixin):
    """Extracted or OCR'd text content linked to a document."""

    __tablename__ = "document_texts"
    __table_args__ = (
        UniqueConstraint("document_id", name="uq_document_texts_document_id"),
        Index("ix_document_texts_document_id", "document_id"),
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
    full_text: Mapped[str | None] = mapped_column(Text)
    cleaned_text: Mapped[str | None] = mapped_column(Text)
    text_length: Mapped[int | None] = mapped_column(Integer)
    language_detected: Mapped[str | None] = mapped_column(String(10))
    extraction_method: Mapped[ExtractionMethod | None] = mapped_column(
        postgres_enum(ExtractionMethod, "extraction_method"),
    )

    document: Mapped[Document] = relationship(back_populates="document_text")
