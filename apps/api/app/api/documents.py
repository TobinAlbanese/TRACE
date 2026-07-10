"""Document ingestion and retrieval API routes."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db.session import get_db
from app.models import Document, DocumentText
from app.models.enums import DocumentType, SourceType
from app.schemas import DocumentRead, DocumentTextRead, DocumentUploadResponse
from app.services.document_ingestion import (
    IngestionError,
    UploadMetadata,
    ingest_document,
)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: Annotated[UploadFile, File(...)],
    title: Annotated[str | None, Form()] = None,
    source_id: Annotated[uuid.UUID | None, Form()] = None,
    source_name: Annotated[str | None, Form()] = None,
    source_type: Annotated[SourceType | None, Form()] = None,
    homepage_url: Annotated[str | None, Form()] = None,
    document_url: Annotated[str | None, Form()] = None,
    author: Annotated[str | None, Form()] = None,
    publisher: Annotated[str | None, Form()] = None,
    publication_date: Annotated[date | None, Form()] = None,
    language: Annotated[str | None, Form()] = None,
    country: Annotated[str | None, Form()] = None,
    region: Annotated[str | None, Form()] = None,
    document_type: Annotated[DocumentType | None, Form()] = None,
    notes: Annotated[str | None, Form()] = None,
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DocumentUploadResponse:
    """Manually ingest a public-source document into the local evidence archive."""
    try:
        result = await ingest_document(
            session=session,
            upload_file=file,
            metadata=UploadMetadata(
                title=title,
                source_id=source_id,
                source_name=source_name,
                source_type=source_type,
                homepage_url=homepage_url,
                document_url=document_url,
                author=author,
                publisher=publisher,
                publication_date=publication_date,
                language=language,
                country=country,
                region=region,
                document_type=document_type,
                notes=notes,
            ),
            settings=settings,
        )
    except IngestionError as exc:
        await session.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    document = result.document
    return DocumentUploadResponse(
        document_id=document.id,
        title=document.title,
        original_filename=document.original_filename,
        archive_path=document.archive_path,
        content_hash_sha256=document.content_hash_sha256,
        duplicate=result.duplicate,
        duplicate_of_document_id=result.duplicate_of_document_id,
        processing_status=document.processing_status,
        extracted_text_length=result.extracted_text_length,
        source_id=result.source.id,
        created_source_id=result.created_source_id,
    )


@router.get("", response_model=list[DocumentRead])
async def list_documents(
    session: AsyncSession = Depends(get_db),
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Document]:
    """Return recently ingested document metadata from PostgreSQL."""
    result = await session.execute(
        select(Document)
        .order_by(Document.collection_date.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


@router.get("/{document_id}", response_model=DocumentRead)
async def get_document(
    document_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
) -> Document:
    """Return metadata for a single ingested document."""
    document = await session.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.get("/{document_id}/text", response_model=DocumentTextRead)
async def get_document_text(
    document_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
) -> DocumentText:
    """Return extracted text for a single ingested document."""
    result = await session.execute(
        select(DocumentText).where(DocumentText.document_id == document_id)
    )
    document_text = result.scalar_one_or_none()
    if document_text is None:
        raise HTTPException(status_code=404, detail="Document text not found")
    return document_text
