"""Tests for Pydantic schema validation."""

from datetime import date, datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.models.enums import (
    DocumentType,
    ExtractionMethod,
    NoteType,
    ProcessingLogStatus,
    ProcessingStatus,
    SourceType,
)
from app.schemas.analyst_note import AnalystNoteCreate
from app.schemas.document import DocumentCreate
from app.schemas.processing_log import ProcessingLogCreate
from app.schemas.source import SourceCreate, SourceUpdate
from app.schemas.tag import TagCreate


def test_source_create_validates() -> None:
    source = SourceCreate(
        name="Example Think Tank",
        source_type=SourceType.WEBSITE,
        homepage_url="https://example.org",
        reliability_score=4,
    )
    assert source.name == "Example Think Tank"
    assert source.reliability_score == 4


def test_source_create_rejects_invalid_reliability_score() -> None:
    with pytest.raises(ValidationError):
        SourceCreate(
            name="Bad Source",
            source_type=SourceType.MANUAL,
            reliability_score=6,
        )


def test_source_update_partial() -> None:
    update = SourceUpdate(description="Updated description")
    assert update.description == "Updated description"
    assert update.name is None


def test_document_create_validates_hash_length() -> None:
    with pytest.raises(ValidationError):
        DocumentCreate(
            source_id=uuid4(),
            title="Test Document",
            document_type=DocumentType.PDF,
            collection_date=datetime.now(timezone.utc),
            content_hash_sha256="tooshort",
            extraction_method=ExtractionMethod.MANUAL_UPLOAD,
        )


def test_document_create_accepts_valid_payload() -> None:
    doc = DocumentCreate(
        source_id=uuid4(),
        title="Public Report 2024",
        document_type=DocumentType.REPORT,
        publication_date=date(2024, 1, 15),
        collection_date=datetime(2024, 2, 1, tzinfo=timezone.utc),
        content_hash_sha256="a" * 64,
        extraction_method=ExtractionMethod.MANUAL_UPLOAD,
        processing_status=ProcessingStatus.PENDING,
    )
    assert doc.title == "Public Report 2024"
    assert len(doc.content_hash_sha256) == 64


def test_analyst_note_create_requires_body() -> None:
    with pytest.raises(ValidationError):
        AnalystNoteCreate(
            document_id=uuid4(),
            body="",
            note_type=NoteType.OBSERVATION,
        )


def test_tag_create_validates_name() -> None:
    tag = TagCreate(name="geopolitics", description="Regional analysis")
    assert tag.name == "geopolitics"


def test_processing_log_create_validates() -> None:
    log = ProcessingLogCreate(
        document_id=uuid4(),
        step_name="normalize",
        status=ProcessingLogStatus.STARTED,
    )
    assert log.step_name == "normalize"
