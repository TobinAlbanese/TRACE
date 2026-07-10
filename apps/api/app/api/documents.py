"""Document ingestion and retrieval API routes."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import Settings, get_settings
from app.db.session import get_db
from app.models import Document, DocumentText, Source
from app.models.enums import DocumentType, SourceType
from app.schemas import (
    ArchiveStatusResponse,
    DocumentDetail,
    DocumentMetadataUpdate,
    DocumentRead,
    DocumentTextRead,
    DocumentUploadResponse,
    MetadataSuggestionItem,
    MetadataSuggestionRead,
    MetadataSuggestionResponse,
    TagSuggestionRead,
)
from app.services.archive_service import archive_status, generate_manifest
from app.services.document_ingestion import (
    IngestionError,
    UploadMetadata,
    ingest_document,
    log_step,
)
from app.models.enums import ProcessingLogStatus
from app.services.metadata_suggestion import suggest_document_metadata
from app.services.opensearch_service import OpenSearchUnavailable, index_document
from app.services.tag_service import attach_tags_to_document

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
    reliability_score: Annotated[int | None, Form(ge=1, le=5)] = None,
    tags: Annotated[list[str] | None, Form()] = None,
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
                reliability_score=reliability_score,
                tags=tags,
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
        tags=result.tags,
        generated_tags=result.generated_tags,
        index_warning=result.index_warning,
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


@router.get("/{document_id}/archive-status", response_model=ArchiveStatusResponse)
async def get_document_archive_status(
    document_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ArchiveStatusResponse:
    """Return integrity status for a document's archived original file."""
    document = await session.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return ArchiveStatusResponse.model_validate(archive_status(document, settings))


@router.post(
    "/{document_id}/suggest-metadata", response_model=MetadataSuggestionResponse
)
async def suggest_metadata(
    document_id: uuid.UUID,
    persist: bool = Query(default=False),
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MetadataSuggestionResponse:
    """Suggest descriptive metadata and tags without making analytical claims."""
    document = await get_document_with_details(session, document_id)
    suggestion = suggest_document_metadata(
        title=document.title,
        filename=document.original_filename or document.title,
        extracted_text=document.document_text.full_text
        if document.document_text
        else None,
        existing_metadata={
            "title": document.title,
            "language": document.language,
            "publication_date": document.publication_date,
            "country": document.country,
            "region": document.region,
            "document_type": document.document_type.value,
            "source_name": document.source.name if document.source else None,
        },
    )
    persisted_tags: list[str] = []
    if persist:
        tags = await attach_tags_to_document(
            session,
            document,
            [tag.name for tag in suggestion.tags],
        )
        persisted_tags = sorted(tag.name for tag in tags)
        await log_step(
            session,
            document.id,
            "metadata_suggestion",
            ProcessingLogStatus.COMPLETED,
            "Suggested descriptive tags persisted.",
        )
        await session.commit()
        document = await get_document_with_details(session, document_id)
        generate_manifest(document, settings)

    return MetadataSuggestionResponse(
        document_id=document_id,
        suggestions=metadata_suggestion_to_schema(suggestion),
        persisted_tags=persisted_tags,
    )


@router.post("/{document_id}/index")
async def index_single_document(
    document_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    """Index a single document into OpenSearch."""
    document = await session.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    try:
        indexed = await index_document(document_id, session, settings)
    except OpenSearchUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=503, detail="OpenSearch indexing failed"
        ) from exc
    if not indexed:
        raise HTTPException(status_code=404, detail="Document not found")
    await log_step(
        session,
        document_id,
        "search_index",
        ProcessingLogStatus.COMPLETED,
        "Document indexed into OpenSearch by API request.",
    )
    await session.commit()
    return {"status": "indexed", "document_id": str(document_id)}


@router.get("/{document_id}", response_model=DocumentDetail)
async def get_document(
    document_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DocumentDetail:
    """Return document metadata, source, tags, and archive status."""
    document = await get_document_with_details(session, document_id)
    return build_document_detail(document, settings)


@router.patch("/{document_id}", response_model=DocumentDetail)
async def update_document_metadata(
    document_id: uuid.UUID,
    payload: DocumentMetadataUpdate,
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DocumentDetail:
    """Update editable document metadata while protecting evidence fields."""
    document = await get_document_with_details(session, document_id)
    data = payload.model_dump(exclude_unset=True)
    raw_tags = data.pop("tags", None)

    if "source_id" in data and data["source_id"] is not None:
        source = await session.get(Source, data["source_id"])
        if source is None:
            raise HTTPException(status_code=400, detail="source_id does not exist")
    if data.get("url") is not None:
        data["url"] = str(data["url"])

    for key, value in data.items():
        setattr(document, key, value)

    if raw_tags is not None:
        await attach_tags_to_document(session, document, raw_tags, replace=True)
        await log_step(
            session,
            document.id,
            "tags_updated",
            ProcessingLogStatus.COMPLETED,
            "Manual document tags updated.",
        )

    await log_step(
        session,
        document.id,
        "metadata_update",
        ProcessingLogStatus.COMPLETED,
        "Editable document metadata updated.",
    )
    await session.commit()

    document = await get_document_with_details(session, document_id)
    generate_manifest(document, settings)
    await log_step(
        session,
        document.id,
        "archive_manifest",
        ProcessingLogStatus.COMPLETED,
        "Archive metadata manifest regenerated after metadata update.",
    )
    await session.commit()
    try:
        await index_document(document_id, session, settings)
    except Exception:  # noqa: BLE001
        pass
    document = await get_document_with_details(session, document_id)
    return build_document_detail(document, settings)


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


async def get_document_with_details(
    session: AsyncSession,
    document_id: uuid.UUID,
) -> Document:
    """Load a document with relationships needed for detail responses."""
    result = await session.execute(
        select(Document)
        .options(
            selectinload(Document.source),
            selectinload(Document.document_text),
            selectinload(Document.tags),
        )
        .where(Document.id == document_id)
        .execution_options(populate_existing=True)
    )
    document = result.scalar_one_or_none()
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


def build_document_detail(document: Document, settings: Settings) -> DocumentDetail:
    """Build a rich detail response without embedding full extracted text."""
    return DocumentDetail(
        id=document.id,
        source_id=document.source_id,
        title=document.title,
        author=document.author,
        publisher=document.publisher,
        url=document.url,
        document_type=document.document_type,
        publication_date=document.publication_date,
        collection_date=document.collection_date,
        language=document.language,
        country=document.country,
        region=document.region,
        archive_path=document.archive_path,
        original_filename=document.original_filename,
        content_hash_sha256=document.content_hash_sha256,
        file_size_bytes=document.file_size_bytes,
        mime_type=document.mime_type,
        processing_status=document.processing_status,
        extraction_method=document.extraction_method,
        is_duplicate=document.is_duplicate,
        duplicate_of_document_id=document.duplicate_of_document_id,
        created_at=document.created_at,
        updated_at=document.updated_at,
        source=document.source,
        tags=sorted(document.tags, key=lambda tag: tag.name),
        archive_status=ArchiveStatusResponse.model_validate(
            archive_status(document, settings)
        ),
        text_length=document.document_text.text_length
        if document.document_text
        else None,
    )


def metadata_suggestion_to_schema(suggestion) -> MetadataSuggestionRead:
    """Convert service suggestion dataclass to response schema."""
    return MetadataSuggestionRead(
        title=_suggestion_item(suggestion.title),
        language=_suggestion_item(suggestion.language),
        publication_date=_suggestion_item(suggestion.publication_date),
        source_name=_suggestion_item(suggestion.source_name),
        country=_suggestion_item(suggestion.country),
        region=_suggestion_item(suggestion.region),
        document_type=_suggestion_item(suggestion.document_type),
        tags=[
            TagSuggestionRead(
                name=tag.name, confidence=tag.confidence, reason=tag.reason
            )
            for tag in suggestion.tags
        ],
    )


def _suggestion_item(item) -> MetadataSuggestionItem | None:
    if item is None:
        return None
    return MetadataSuggestionItem(
        value=item.value,
        confidence=item.confidence,
        reason=item.reason,
    )
