"""Tag model — reusable tags for organizing documents."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.document import Document
    from app.models.document_tag import DocumentTag


class Tag(Base, TimestampMixin):
    """Reusable tag for document organization."""

    __tablename__ = "tags"
    __table_args__ = (
        UniqueConstraint("name", name="uq_tags_name"),
        Index("ix_tags_name", "name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    document_tags: Mapped[list[DocumentTag]] = relationship(
        back_populates="tag",
        cascade="all, delete-orphan",
    )
    documents: Mapped[list[Document]] = relationship(
        secondary="document_tags",
        back_populates="tags",
        viewonly=True,
    )
