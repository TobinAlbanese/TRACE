"""Manual document ingestion service for TRACE."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import Settings
from app.models import Document, DocumentTag, DocumentText, ProcessingLog, Source
from app.models.enums import (
    DocumentType,
    ExtractionMethod,
    ProcessingLogStatus,
    ProcessingStatus,
    SourceType,
)
from app.services.archive_service import (
    archive_root,
    build_archive_path,
    calculate_sha256,
    generate_manifest,
    preserve_original_file,
    safe_filename_from_upload,
)
from app.services.metadata_suggestion import (
    DocumentMetadataSuggestion,
    high_confidence_tag_names,
    suggest_document_metadata,
)
from app.services.opensearch_service import OpenSearchUnavailable, index_document
from app.services.tag_service import attach_tags_to_document
from app.services.text_extraction import TextExtractionError, extract_text
from app.utils.datetime import utc_now_naive

ALLOWED_EXTENSIONS = {"pdf", "txt", "md", "html", "htm"}
ALLOWED_MIME_TYPES = {
    "pdf": {"application/pdf", "application/octet-stream"},
    "txt": {"text/plain", "application/octet-stream"},
    "md": {"text/markdown", "text/plain", "application/octet-stream"},
    "html": {"text/html", "application/xhtml+xml", "application/octet-stream"},
    "htm": {"text/html", "application/xhtml+xml", "application/octet-stream"},
}
DEFAULT_SOURCE_NAME = "Manual Upload"
READ_CHUNK_SIZE = 1024 * 1024


class IngestionError(Exception):
    """Raised when a manual upload cannot be ingested."""


@dataclass(frozen=True)
class UploadMetadata:
    """Optional metadata supplied with a manual upload."""

    title: str | None = None
    source_id: uuid.UUID | None = None
    source_name: str | None = None
    source_type: SourceType | None = None
    homepage_url: str | None = None
    document_url: str | None = None
    author: str | None = None
    publisher: str | None = None
    publication_date: date | None = None
    language: str | None = None
    country: str | None = None
    region: str | None = None
    document_type: DocumentType | None = None
    notes: str | None = None
    reliability_score: int | None = None
    tags: list[str] | None = None


@dataclass(frozen=True)
class IngestionResult:
    """Structured result returned after a manual document upload."""

    document: Document
    source: Source
    duplicate: bool
    duplicate_of_document_id: uuid.UUID | None
    extracted_text_length: int
    created_source_id: uuid.UUID | None
    tags: list[str]
    generated_tags: list[str]
    metadata_suggestion: DocumentMetadataSuggestion | None = None
    index_warning: str | None = None


async def ingest_document(
    *,
    session: AsyncSession,
    upload_file: UploadFile,
    metadata: UploadMetadata,
    settings: Settings,
) -> IngestionResult:
    """Validate, archive, extract, and persist a manually uploaded document."""
    original_filename = upload_file.filename or "uploaded"
    safe_filename = safe_filename_from_upload(original_filename)
    extension = get_supported_extension(safe_filename)
    validate_mime_type(extension, upload_file.content_type)

    file_bytes = await read_upload_bytes(
        upload_file,
        max_bytes=settings.max_upload_size_mb * 1024 * 1024,
    )
    content_hash = calculate_sha256(file_bytes)
    file_size = len(file_bytes)

    existing_document = await find_existing_document(session, content_hash)
    if existing_document is not None:
        await log_step(
            session,
            existing_document.id,
            "upload",
            ProcessingLogStatus.COMPLETED,
            "Duplicate upload received; existing document returned.",
        )
        await log_step(
            session,
            existing_document.id,
            "hash",
            ProcessingLogStatus.COMPLETED,
            f"SHA-256 matched existing document: {content_hash}",
        )
        await log_step(
            session,
            existing_document.id,
            "duplicate_check",
            ProcessingLogStatus.COMPLETED,
            "Duplicate detected; archive write skipped.",
        )
        await mark_document_duplicate(session, existing_document)
        await session.commit()
        await session.refresh(existing_document)
        return IngestionResult(
            document=existing_document,
            source=existing_document.source,
            duplicate=True,
            duplicate_of_document_id=existing_document.id,
            extracted_text_length=existing_document.document_text.text_length
            if existing_document.document_text
            else 0,
            created_source_id=None,
            tags=[
                document_tag.tag.name
                for document_tag in existing_document.document_tags
            ],
            generated_tags=[],
        )

    source, created_source = await resolve_source(session, metadata)
    collection_date = utc_now_naive()
    document = Document(
        source_id=source.id,
        title=metadata.title or Path(safe_filename).stem or original_filename,
        author=metadata.author,
        publisher=metadata.publisher,
        url=metadata.document_url,
        document_type=metadata.document_type or document_type_from_extension(extension),
        publication_date=metadata.publication_date,
        collection_date=collection_date,
        language=metadata.language,
        country=metadata.country,
        region=metadata.region,
        archive_path=None,
        original_filename=original_filename,
        content_hash_sha256=content_hash,
        file_size_bytes=file_size,
        mime_type=upload_file.content_type,
        processing_status=ProcessingStatus.PROCESSING,
        extraction_method=ExtractionMethod.MANUAL_UPLOAD,
        is_duplicate=False,
        duplicate_of_document_id=None,
    )
    document.source = source
    session.add(document)
    await session.flush()

    await log_step(
        session,
        document.id,
        "upload",
        ProcessingLogStatus.STARTED,
        "Manual upload accepted for ingestion.",
    )
    await log_step(
        session,
        document.id,
        "file_validation",
        ProcessingLogStatus.COMPLETED,
        "File extension, MIME type, and size validated.",
    )
    await log_step(
        session,
        document.id,
        "hash",
        ProcessingLogStatus.COMPLETED,
        f"SHA-256 generated: {content_hash}",
    )
    await log_step(
        session,
        document.id,
        "duplicate_check",
        ProcessingLogStatus.COMPLETED,
        "No duplicate document found.",
    )

    archive_path = build_archive_path(
        archive_root_path=archive_root(settings),
        collection_date=collection_date,
        document_id=document.id,
        content_hash=content_hash,
        safe_filename=safe_filename,
    )
    await mark_document_archived(session, document)
    preserve_original_file(archive_path, file_bytes, archive_root(settings))
    document.archive_path = str(archive_path)
    await log_step(
        session,
        document.id,
        "archive",
        ProcessingLogStatus.COMPLETED,
        f"Original file archived at {archive_path}",
    )

    try:
        await mark_document_extracting(session, document)
        extracted_text = extract_text(file_bytes, extension)
    except TextExtractionError as exc:
        await mark_document_failed(
            session, document, "Text extraction failed.", str(exc)
        )
        await session.commit()
        await session.refresh(document)
        raise IngestionError("Text extraction failed") from exc

    metadata_suggestion = suggest_document_metadata(
        title=metadata.title,
        filename=original_filename,
        extracted_text=extracted_text,
        existing_metadata={
            "title": metadata.title,
            "language": metadata.language,
            "publication_date": metadata.publication_date,
            "country": metadata.country,
            "region": metadata.region,
            "document_type": metadata.document_type.value
            if metadata.document_type
            else None,
            "source_name": metadata.source_name,
        },
    )
    apply_metadata_suggestions(document, metadata, metadata_suggestion)

    text_length = len(extracted_text)
    session.add(
        DocumentText(
            document_id=document.id,
            full_text=extracted_text,
            cleaned_text=extracted_text,
            text_length=text_length,
            language_detected=document.language,
            extraction_method=extraction_method_from_extension(extension),
        )
    )
    await log_step(
        session,
        document.id,
        "text_extraction",
        ProcessingLogStatus.COMPLETED,
        f"Extracted {text_length} characters.",
    )
    manual_tags = await attach_tags_to_document(session, document, metadata.tags)
    generated_tag_names = [
        tag_name
        for tag_name in high_confidence_tag_names(metadata_suggestion)
        if tag_name not in {tag.name for tag in manual_tags}
    ]
    generated_tags = await attach_tags_to_document(
        session,
        document,
        generated_tag_names,
    )
    await mark_document_completed(session, document)

    await session.flush()
    await session.refresh(document)
    generate_manifest(document, settings)
    await log_step(
        session,
        document.id,
        "archive_manifest",
        ProcessingLogStatus.COMPLETED,
        "Archive metadata manifest generated.",
    )
    await session.commit()
    index_warning = await index_document_best_effort(session, document.id, settings)
    await session.refresh(document)
    await session.refresh(source)
    return IngestionResult(
        document=document,
        source=source,
        duplicate=False,
        duplicate_of_document_id=None,
        extracted_text_length=text_length,
        created_source_id=created_source.id if created_source else None,
        tags=sorted({tag.name for tag in [*manual_tags, *generated_tags]}),
        generated_tags=[tag.name for tag in generated_tags],
        metadata_suggestion=metadata_suggestion,
        index_warning=index_warning,
    )


def get_supported_extension(filename: str) -> str:
    """Return a supported file extension or raise an ingestion error."""
    extension = Path(filename).suffix.lower().lstrip(".")
    if extension not in ALLOWED_EXTENSIONS:
        raise IngestionError(f"Unsupported file extension: {extension or '<none>'}")
    return extension


def validate_mime_type(extension: str, content_type: str | None) -> None:
    """Reject MIME types that clearly conflict with the supported extension."""
    if not content_type:
        return
    media_type = content_type.split(";", maxsplit=1)[0].lower()
    if media_type not in ALLOWED_MIME_TYPES[extension]:
        raise IngestionError(f"Unsupported MIME type for .{extension}: {content_type}")


async def read_upload_bytes(upload_file: UploadFile, max_bytes: int) -> bytes:
    """Read an upload into memory while enforcing the configured size limit."""
    chunks: list[bytes] = []
    total_size = 0
    while chunk := await upload_file.read(READ_CHUNK_SIZE):
        total_size += len(chunk)
        if total_size > max_bytes:
            raise IngestionError("Uploaded file exceeds the configured size limit")
        chunks.append(chunk)
    if not chunks:
        raise IngestionError("Uploaded file is empty")
    return b"".join(chunks)


async def resolve_source(
    session: AsyncSession,
    metadata: UploadMetadata,
) -> tuple[Source, Source | None]:
    """Resolve an existing source or create/reuse a manual-upload source."""
    if metadata.source_id is not None:
        source = await session.get(Source, metadata.source_id)
        if source is None:
            raise IngestionError("source_id does not reference an existing source")
        return source, None

    source_name = metadata.source_name or DEFAULT_SOURCE_NAME
    result = await session.execute(select(Source).where(Source.name == source_name))
    source = result.scalar_one_or_none()
    if source is not None:
        return source, None

    source = Source(
        name=source_name,
        source_type=metadata.source_type or SourceType.MANUAL,
        homepage_url=metadata.homepage_url,
        description=None,
        country=metadata.country,
        region=metadata.region,
        language=metadata.language,
        reliability_score=metadata.reliability_score,
        notes=metadata.notes,
    )
    session.add(source)
    await session.flush()
    return source, source


async def find_existing_document(
    session: AsyncSession,
    content_hash: str,
) -> Document | None:
    """Find the canonical document for a content hash, if it exists."""
    result = await session.execute(
        select(Document)
        .options(
            selectinload(Document.document_text),
            selectinload(Document.source),
            selectinload(Document.document_tags).selectinload(DocumentTag.tag),
        )
        .where(Document.content_hash_sha256 == content_hash)
        .where(Document.is_duplicate.is_(False))
        .limit(1)
    )
    return result.scalar_one_or_none()


def document_type_from_extension(extension: str) -> DocumentType:
    """Map an upload extension to the closest Stage 1 document type."""
    if extension == "pdf":
        return DocumentType.PDF
    if extension in {"html", "htm"}:
        return DocumentType.HTML
    if extension in {"txt", "md"}:
        return DocumentType.TEXT
    return DocumentType.OTHER


def extraction_method_from_extension(extension: str) -> ExtractionMethod:
    """Map extension to the extraction method used for DocumentText."""
    if extension == "pdf":
        return ExtractionMethod.PDF_EXTRACT
    if extension in {"html", "htm"}:
        return ExtractionMethod.HTML_EXTRACT
    return ExtractionMethod.TEXT_EXTRACT


def apply_metadata_suggestions(
    document: Document,
    metadata: UploadMetadata,
    suggestion: DocumentMetadataSuggestion,
) -> None:
    """Apply conservative suggestions only where user metadata is blank."""
    if metadata.title is None and suggestion.title is not None:
        document.title = suggestion.title.value
    if metadata.language is None and suggestion.language is not None:
        document.language = suggestion.language.value
    if metadata.country is None and suggestion.country is not None:
        document.country = suggestion.country.value
    if metadata.region is None and suggestion.region is not None:
        document.region = suggestion.region.value
    if metadata.document_type is None and suggestion.document_type is not None:
        try:
            document.document_type = DocumentType(suggestion.document_type.value)
        except ValueError:
            pass
    if (
        metadata.publication_date is None
        and suggestion.publication_date is not None
        and len(suggestion.publication_date.value) == 10
    ):
        try:
            document.publication_date = date.fromisoformat(
                suggestion.publication_date.value
            )
        except ValueError:
            pass


async def index_document_best_effort(
    session: AsyncSession,
    document_id: uuid.UUID,
    settings: Settings,
) -> str | None:
    """Index into OpenSearch if available; never fail ingestion if it is not."""
    try:
        await index_document(document_id, session, settings)
    except OpenSearchUnavailable as exc:
        await log_step(
            session,
            document_id,
            "search_index",
            ProcessingLogStatus.FAILED,
            "OpenSearch indexing skipped or unavailable.",
            error_details=str(exc),
        )
        await session.commit()
        return str(exc)
    except Exception as exc:  # noqa: BLE001
        await log_step(
            session,
            document_id,
            "search_index",
            ProcessingLogStatus.FAILED,
            "OpenSearch indexing failed; document remains preserved in PostgreSQL.",
            error_details=str(exc),
        )
        await session.commit()
        return str(exc)

    await log_step(
        session,
        document_id,
        "search_index",
        ProcessingLogStatus.COMPLETED,
        "Document indexed into OpenSearch.",
    )
    await session.commit()
    return None


async def mark_document_archived(session: AsyncSession, document: Document) -> None:
    """Mark a document as archived using the existing processing enum."""
    document.processing_status = ProcessingStatus.PROCESSING
    await log_step(
        session,
        document.id,
        "archive",
        ProcessingLogStatus.STARTED,
        "Preserving original file in evidence archive.",
    )


async def mark_document_extracting(session: AsyncSession, document: Document) -> None:
    """Mark a document as extracting using the existing processing enum."""
    document.processing_status = ProcessingStatus.PROCESSING
    await log_step(
        session,
        document.id,
        "text_extraction",
        ProcessingLogStatus.STARTED,
        "Basic text extraction started.",
    )


async def mark_document_completed(session: AsyncSession, document: Document) -> None:
    """Mark a document as completed using the existing indexed enum value."""
    document.processing_status = ProcessingStatus.INDEXED
    await log_step(
        session,
        document.id,
        "document_completed",
        ProcessingLogStatus.COMPLETED,
        "Manual ingestion completed.",
    )


async def mark_document_failed(
    session: AsyncSession,
    document: Document,
    message: str,
    error_details: str | None = None,
) -> None:
    """Mark a document as failed and write a processing log."""
    document.processing_status = ProcessingStatus.FAILED
    await log_step(
        session,
        document.id,
        "text_extraction",
        ProcessingLogStatus.FAILED,
        message,
        error_details=error_details,
    )


async def mark_document_duplicate(session: AsyncSession, document: Document) -> None:
    """Log duplicate detection without changing the canonical document status."""
    await log_step(
        session,
        document.id,
        "duplicate_detected",
        ProcessingLogStatus.COMPLETED,
        "Duplicate upload mapped to this canonical document.",
    )


async def log_step(
    session: AsyncSession,
    document_id: uuid.UUID,
    step_name: str,
    status: ProcessingLogStatus,
    message: str | None = None,
    error_details: str | None = None,
) -> None:
    """Create a processing log entry for a document ingestion step."""
    now = utc_now_naive()
    session.add(
        ProcessingLog(
            document_id=document_id,
            step_name=step_name,
            status=status,
            message=message,
            error_details=error_details,
            started_at=now,
            completed_at=now,
        )
    )
