"""Document model — archived public-source document metadata."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import (
    DocumentType,
    ExtractionMethod,
    ProcessingStatus,
    postgres_enum,
)

if TYPE_CHECKING:
    from app.models.analyst_note import AnalystNote
    from app.models.document_tag import DocumentTag
    from app.models.document_text import DocumentText
    from app.models.processing_log import ProcessingLog
    from app.models.source import Source
    from app.models.tag import Tag


class Document(Base, TimestampMixin):
    """Main metadata record for an archived public-source document."""

    __tablename__ = "documents"
    __table_args__ = (
        Index("ix_documents_source_id", "source_id"),
        Index("ix_documents_content_hash_sha256", "content_hash_sha256"),
        Index("ix_documents_processing_status", "processing_status"),
        Index("ix_documents_collection_date", "collection_date"),
        Index("ix_documents_publication_date", "publication_date"),
        Index(
            "uq_documents_content_hash_canonical",
            "content_hash_sha256",
            unique=True,
            postgresql_where=text("is_duplicate IS FALSE"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("sources.id", ondelete="RESTRICT"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    author: Mapped[str | None] = mapped_column(String(500))
    publisher: Mapped[str | None] = mapped_column(String(500))
    url: Mapped[str | None] = mapped_column(String(2048))
    document_type: Mapped[DocumentType] = mapped_column(
        postgres_enum(DocumentType, "document_type"),
        nullable=False,
    )
    publication_date: Mapped[date | None] = mapped_column(Date)
    collection_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        nullable=False,
    )
    language: Mapped[str | None] = mapped_column(String(10))
    country: Mapped[str | None] = mapped_column(String(100))
    region: Mapped[str | None] = mapped_column(String(100))
    archive_path: Mapped[str | None] = mapped_column(String(1024))
    original_filename: Mapped[str | None] = mapped_column(String(500))
    content_hash_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    mime_type: Mapped[str | None] = mapped_column(String(255))
    processing_status: Mapped[ProcessingStatus] = mapped_column(
        postgres_enum(ProcessingStatus, "processing_status"),
        nullable=False,
        default=ProcessingStatus.PENDING,
    )
    extraction_method: Mapped[ExtractionMethod] = mapped_column(
        postgres_enum(ExtractionMethod, "extraction_method"),
        nullable=False,
    )
    is_duplicate: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    duplicate_of_document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("documents.id", ondelete="SET NULL"),
    )

    source: Mapped[Source] = relationship(back_populates="documents")
    duplicate_of: Mapped[Document | None] = relationship(
        remote_side="Document.id",
        back_populates="duplicates",
    )
    duplicates: Mapped[list[Document]] = relationship(back_populates="duplicate_of")
    document_text: Mapped[DocumentText | None] = relationship(
        back_populates="document",
        uselist=False,
        cascade="all, delete-orphan",
    )
    analyst_notes: Mapped[list[AnalystNote]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )
    processing_logs: Mapped[list[ProcessingLog]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )
    document_tags: Mapped[list[DocumentTag]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )
    tags: Mapped[list[Tag]] = relationship(
        secondary="document_tags",
        back_populates="documents",
        viewonly=True,
    )
