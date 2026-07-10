"""Build normalized search documents from PostgreSQL source-of-truth records."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import AnalystNote, Document


async def build_search_document(
    document_id: uuid.UUID,
    session: AsyncSession,
) -> dict[str, Any] | None:
    """Build the normalized document indexed into OpenSearch."""
    result = await session.execute(
        select(Document)
        .options(
            selectinload(Document.source),
            selectinload(Document.document_text),
            selectinload(Document.tags),
            selectinload(Document.analyst_notes),
        )
        .where(Document.id == document_id)
    )
    document = result.scalar_one_or_none()
    if document is None:
        return None
    return build_search_document_from_model(document)


def build_search_document_from_model(document: Document) -> dict[str, Any]:
    """Build the normalized search representation from a loaded model."""
    text = ""
    text_length = 0
    if document.document_text is not None:
        text = (
            document.document_text.cleaned_text
            or document.document_text.full_text
            or ""
        )
        text_length = document.document_text.text_length or len(text)

    notes_text = "\n".join(_note_to_text(note) for note in document.analyst_notes)
    if notes_text:
        text = f"{text}\n\n{notes_text}".strip()

    return {
        "document_id": str(document.id),
        "title": document.title,
        "source_id": str(document.source_id),
        "source_name": document.source.name if document.source else None,
        "author": document.author,
        "publisher": document.publisher,
        "url": document.url,
        "document_type": document.document_type.value,
        "publication_date": _isoformat(document.publication_date),
        "collection_date": _isoformat(document.collection_date),
        "language": document.language,
        "country": document.country,
        "region": document.region,
        "tags": sorted(tag.name for tag in document.tags),
        "archive_path": document.archive_path,
        "content_hash_sha256": document.content_hash_sha256,
        "processing_status": document.processing_status.value,
        "text": text,
        "text_length": text_length,
        "created_at": _isoformat(document.created_at),
        "updated_at": _isoformat(document.updated_at),
    }


def _note_to_text(note: AnalystNote) -> str:
    title = note.title or ""
    return f"{title}\n{note.body}".strip()


def _isoformat(value: date | datetime | None) -> str | None:
    return value.isoformat() if value is not None else None
