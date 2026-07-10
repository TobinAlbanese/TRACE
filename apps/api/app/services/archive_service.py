"""Evidence archive utilities for preserved original documents."""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from app.config import Settings
from app.models import Document

SAFE_FILENAME_PATTERN = re.compile(r"[^A-Za-z0-9._-]+")
HASH_CHUNK_SIZE = 1024 * 1024


class ArchiveError(Exception):
    """Raised when an archive path or file operation is unsafe or invalid."""


@dataclass(frozen=True)
class ArchiveStatus:
    """Integrity status for an archived original evidence file."""

    document_id: uuid.UUID
    archive_path: str | None
    archive_exists: bool
    expected_sha256: str
    current_sha256: str | None
    hash_matches: bool
    file_size_bytes: int | None
    current_file_size_bytes: int | None
    processing_status: str


def safe_filename_from_upload(filename: str) -> str:
    """Return a basename-only filename safe for archive paths."""
    basename = Path(filename).name.strip().replace(" ", "_")
    safe = SAFE_FILENAME_PATTERN.sub("_", basename).strip("._")
    return safe or "uploaded"


def calculate_sha256(file_bytes: bytes) -> str:
    """Calculate the SHA-256 hash for evidence bytes."""
    return hashlib.sha256(file_bytes).hexdigest()


def calculate_file_sha256(path: Path) -> str:
    """Calculate the SHA-256 hash for a file on disk."""
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(HASH_CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def archive_root(settings: Settings) -> Path:
    """Return the configured archive root as an absolute path."""
    return Path(settings.archive_root).resolve()


def build_archive_path(
    *,
    archive_root_path: Path,
    collection_date: datetime,
    document_id: uuid.UUID,
    content_hash: str,
    safe_filename: str,
) -> Path:
    """Build the deterministic archive path for original evidence."""
    date_path = collection_date.strftime("%Y/%m/%d")
    filename = f"{document_id}_{content_hash[:12]}_{safe_filename}"
    return archive_root_path / "raw" / date_path / filename


def build_manifest_path(
    *,
    archive_root_path: Path,
    collection_date: datetime,
    document_id: uuid.UUID,
) -> Path:
    """Build the deterministic metadata manifest path for a document."""
    date_path = collection_date.strftime("%Y/%m/%d")
    return archive_root_path / "metadata" / date_path / f"{document_id}.json"


def ensure_safe_archive_path(path: Path, archive_root_path: Path) -> Path:
    """Resolve an archive path and ensure it stays inside the archive root."""
    resolved_root = archive_root_path.resolve()
    resolved_path = path.resolve()
    if resolved_path != resolved_root and resolved_root not in resolved_path.parents:
        raise ArchiveError("Archive path is outside the configured archive root")
    return resolved_path


def resolve_document_archive_path(
    document: Document, settings: Settings
) -> Path | None:
    """Resolve a document archive path for backend-only file checks."""
    if document.archive_path is None:
        return None
    candidate = Path(document.archive_path)
    return ensure_safe_archive_path(candidate, archive_root(settings))


def preserve_original_file(
    path: Path, file_bytes: bytes, archive_root_path: Path
) -> None:
    """Persist original evidence bytes without overwriting existing files."""
    safe_path = ensure_safe_archive_path(path, archive_root_path)
    safe_path.parent.mkdir(parents=True, exist_ok=True)
    with safe_path.open("xb") as archive_file:
        archive_file.write(file_bytes)


def archive_status(document: Document, settings: Settings) -> ArchiveStatus:
    """Verify that a document's archived original exists and matches metadata."""
    path = resolve_document_archive_path(document, settings)
    if path is None or not path.exists():
        return ArchiveStatus(
            document_id=document.id,
            archive_path=document.archive_path,
            archive_exists=False,
            expected_sha256=document.content_hash_sha256,
            current_sha256=None,
            hash_matches=False,
            file_size_bytes=document.file_size_bytes,
            current_file_size_bytes=None,
            processing_status=document.processing_status.value,
        )

    current_sha256 = calculate_file_sha256(path)
    return ArchiveStatus(
        document_id=document.id,
        archive_path=document.archive_path,
        archive_exists=True,
        expected_sha256=document.content_hash_sha256,
        current_sha256=current_sha256,
        hash_matches=current_sha256 == document.content_hash_sha256,
        file_size_bytes=document.file_size_bytes,
        current_file_size_bytes=path.stat().st_size,
        processing_status=document.processing_status.value,
    )


def generate_manifest(document: Document, settings: Settings) -> Path:
    """Generate a JSON metadata manifest for a document."""
    manifest_path = build_manifest_path(
        archive_root_path=archive_root(settings),
        collection_date=document.collection_date,
        document_id=document.id,
    )
    safe_manifest_path = ensure_safe_archive_path(manifest_path, archive_root(settings))
    safe_manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with safe_manifest_path.open("w", encoding="utf-8") as manifest_file:
        json.dump(manifest_payload(document), manifest_file, indent=2, sort_keys=True)
        manifest_file.write("\n")
    return safe_manifest_path


def manifest_payload(document: Document) -> dict[str, Any]:
    """Return the JSON-serializable manifest payload for a document."""
    source = document.source
    return {
        "document_id": str(document.id),
        "title": document.title,
        "source_id": str(document.source_id),
        "source_name": source.name if source else None,
        "original_filename": document.original_filename,
        "archive_path": document.archive_path,
        "content_hash_sha256": document.content_hash_sha256,
        "file_size_bytes": document.file_size_bytes,
        "mime_type": document.mime_type,
        "document_type": document.document_type.value,
        "publication_date": _isoformat(document.publication_date),
        "collection_date": _isoformat(document.collection_date),
        "language": document.language,
        "country": document.country,
        "region": document.region,
        "url": document.url,
        "processing_status": document.processing_status.value,
        "extraction_method": document.extraction_method.value,
        "created_at": _isoformat(document.created_at),
        "updated_at": _isoformat(document.updated_at),
    }


def _isoformat(value: date | datetime | None) -> str | None:
    """Return ISO format for date-like values."""
    return value.isoformat() if value is not None else None
