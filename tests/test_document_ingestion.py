"""Tests for Stage 2 manual document ingestion."""

from __future__ import annotations

import asyncio
import hashlib
import json
from collections.abc import AsyncGenerator, Generator
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.api.search as search_api
from app.config import Settings, get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import Document, DocumentText, ProcessingLog, Tag
from app.services.archive_service import (
    archive_status,
    build_archive_path,
    calculate_file_sha256,
    calculate_sha256,
    preserve_original_file,
    safe_filename_from_upload,
)
from app.services.metadata_suggestion import suggest_document_metadata, suggest_tags
from app.services.opensearch_service import DOCUMENT_INDEX_BODY, OpenSearchIndexMissing
from app.services.search_document_builder import build_search_document
from app.utils.datetime import utc_now_naive


@pytest.fixture
def ingestion_client(
    tmp_path: Path,
) -> Generator[tuple[TestClient, Settings], None, None]:
    """Provide a TestClient backed by an isolated SQLite database and archive."""
    database_path = tmp_path / "trace-test.db"
    archive_root = tmp_path / "archive"
    settings = Settings(
        database_url=f"sqlite+aiosqlite:///{database_path}",
        archive_root=str(archive_root),
        max_upload_size_mb=1,
        app_debug=False,
        opensearch_enabled=False,
    )
    engine = create_async_engine(settings.database_url)
    sessionmaker = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def setup_database() -> None:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def teardown_database() -> None:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
        await engine.dispose()

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with sessionmaker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: settings
    asyncio.run(setup_database())

    with TestClient(app) as client:
        yield client, settings

    app.dependency_overrides.clear()
    asyncio.run(teardown_database())


def upload(
    client: TestClient,
    filename: str,
    content: bytes,
    content_type: str,
    **fields: Any,
) -> Any:
    """Upload a document fixture to the ingestion endpoint."""
    form_fields = {
        "title": "Example Public Report",
        "source_name": "Manual Upload",
        "document_type": "report",
        "region": "Eastern Europe",
    }
    form_fields.update(fields)
    return client.post(
        "/documents/upload",
        data=form_fields,
        files={"file": (filename, content, content_type)},
    )


def make_pdf_bytes() -> bytes:
    """Create a minimal PDF fixture without adding a heavy test dependency."""
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def test_utc_now_naive_returns_timezone_naive_datetime() -> None:
    now = utc_now_naive()

    assert now.tzinfo is None


def test_upload_txt_file_successfully(ingestion_client) -> None:
    client, settings = ingestion_client
    content = b"Public report text for TRACE ingestion."

    response = upload(client, "report.txt", content, "text/plain")

    assert response.status_code == 200
    payload = response.json()
    assert payload["title"] == "Example Public Report"
    assert payload["original_filename"] == "report.txt"
    assert payload["content_hash_sha256"] == hashlib.sha256(content).hexdigest()
    assert payload["duplicate"] is False
    assert payload["processing_status"] == "indexed"
    assert payload["extracted_text_length"] == len(content.decode())
    assert payload["index_warning"] == "OpenSearch is disabled"

    archive_path = Path(payload["archive_path"])
    assert archive_path.exists()
    assert archive_path.read_bytes() == content
    assert archive_path.is_relative_to(Path(settings.archive_root) / "raw")


def test_upload_stores_utc_naive_timestamps_for_database_writes(
    ingestion_client,
) -> None:
    client, _ = ingestion_client
    response = upload(client, "timezone-safe.txt", b"Timestamp check.", "text/plain")
    document_id = UUID(response.json()["document_id"])

    async def inspect_database() -> tuple[datetime, list[tuple[datetime, datetime]]]:
        async for session in app.dependency_overrides[get_db]():
            document = await session.get(Document, document_id)
            assert document is not None
            log_rows = await session.execute(
                select(ProcessingLog).where(ProcessingLog.document_id == document_id)
            )
            return document.collection_date, [
                (log.started_at, log.completed_at)
                for log in log_rows.scalars().all()
                if log.started_at is not None and log.completed_at is not None
            ]
        raise AssertionError("database override did not yield a session")

    collection_date, log_timestamps = asyncio.run(inspect_database())

    assert collection_date.tzinfo is None
    assert log_timestamps
    assert all(start.tzinfo is None for start, _ in log_timestamps)
    assert all(completed.tzinfo is None for _, completed in log_timestamps)


def test_archive_service_path_safety_and_sha_verification(tmp_path: Path) -> None:
    archive_root = tmp_path / "archive"
    content = b"archive verification bytes"
    safe_filename = safe_filename_from_upload("../../Bad Report!.txt")
    archive_path = build_archive_path(
        archive_root_path=archive_root,
        collection_date=datetime(2026, 7, 9, tzinfo=UTC),
        document_id=UUID("11111111-1111-4111-8111-111111111111"),
        content_hash=calculate_sha256(content),
        safe_filename=safe_filename,
    )

    preserve_original_file(archive_path, content, archive_root)

    assert safe_filename == "Bad_Report_.txt"
    assert archive_path.exists()
    assert calculate_file_sha256(archive_path) == hashlib.sha256(content).hexdigest()


def test_upload_markdown_file_successfully(ingestion_client) -> None:
    client, _ = ingestion_client

    response = upload(
        client,
        "brief.md",
        b"# Heading\n\nEvidence-backed note.",
        "text/markdown",
        document_type="text",
    )

    assert response.status_code == 200
    text_response = client.get(f"/documents/{response.json()['document_id']}/text")
    assert text_response.status_code == 200
    assert "Evidence-backed note." in text_response.json()["full_text"]


def test_upload_html_file_successfully(ingestion_client) -> None:
    client, _ = ingestion_client
    html = b"<html><body><h1>Visible</h1><script>hidden()</script></body></html>"

    response = upload(client, "page.html", html, "text/html", document_type="html")

    assert response.status_code == 200
    text_response = client.get(f"/documents/{response.json()['document_id']}/text")
    assert text_response.status_code == 200
    payload = text_response.json()
    assert "Visible" in payload["full_text"]
    assert "hidden" not in payload["full_text"]


def test_upload_pdf_file_successfully(ingestion_client) -> None:
    client, _ = ingestion_client

    response = upload(
        client,
        "blank.pdf",
        make_pdf_bytes(),
        "application/pdf",
        document_type="pdf",
    )

    assert response.status_code == 200
    assert response.json()["processing_status"] == "indexed"


def test_reject_unsupported_file_type(ingestion_client) -> None:
    client, _ = ingestion_client

    response = upload(client, "data.json", b"{}", "application/json")

    assert response.status_code == 400
    assert "Unsupported file extension" in response.json()["detail"]


def test_duplicate_upload_returns_existing_document(ingestion_client) -> None:
    client, _ = ingestion_client
    content = b"Duplicate evidence bytes."

    first_response = upload(client, "duplicate.txt", content, "text/plain")
    second_response = upload(client, "duplicate.txt", content, "text/plain")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    first_payload = first_response.json()
    second_payload = second_response.json()
    assert second_payload["duplicate"] is True
    assert second_payload["document_id"] == first_payload["document_id"]
    assert second_payload["duplicate_of_document_id"] == first_payload["document_id"]
    assert second_payload["archive_path"] == first_payload["archive_path"]


def test_ingestion_persists_rows_and_processing_logs(ingestion_client) -> None:
    client, _ = ingestion_client
    response = upload(client, "rows.txt", b"Rows and logs.", "text/plain")
    document_id = UUID(response.json()["document_id"])

    async def inspect_database() -> tuple[int, int, int, set[str]]:
        async for session in app.dependency_overrides[get_db]():
            document_count = await session.scalar(
                select(func.count()).select_from(Document)
            )
            text_count = await session.scalar(
                select(func.count()).select_from(DocumentText)
            )
            log_count = await session.scalar(
                select(func.count()).select_from(ProcessingLog)
            )
            log_rows = await session.execute(
                select(ProcessingLog.step_name).where(
                    ProcessingLog.document_id == document_id
                )
            )
            tag_count = await session.scalar(select(func.count()).select_from(Tag))
            return (
                document_count or 0,
                text_count or 0,
                log_count or 0,
                set(log_rows.scalars().all()),
                tag_count or 0,
            )
        raise AssertionError("database override did not yield a session")

    document_count, text_count, log_count, step_names, tag_count = asyncio.run(
        inspect_database()
    )
    assert document_count == 1
    assert text_count == 1
    assert tag_count == 0
    assert log_count >= 9
    assert {
        "upload",
        "file_validation",
        "hash",
        "duplicate_check",
        "archive",
        "text_extraction",
        "document_completed",
        "archive_manifest",
    }.issubset(step_names)


def test_document_retrieval_endpoints(ingestion_client) -> None:
    client, _ = ingestion_client
    response = upload(client, "retrieve.txt", b"Retrieve this text.", "text/plain")
    document_id = response.json()["document_id"]

    list_response = client.get("/documents")
    detail_response = client.get(f"/documents/{document_id}")
    text_response = client.get(f"/documents/{document_id}/text")

    assert list_response.status_code == 200
    assert any(doc["id"] == document_id for doc in list_response.json())
    assert detail_response.status_code == 200
    assert detail_response.json()["id"] == document_id
    assert "full_text" not in detail_response.json()
    assert text_response.status_code == 200
    assert text_response.json()["full_text"] == "Retrieve this text."


def test_upload_creates_manifest_and_normalized_tags(ingestion_client) -> None:
    client, settings = ingestion_client
    content = b"Russian cyber activity targeted Ukrainian energy infrastructure."

    response = upload(
        client,
        "tagged.txt",
        content,
        "text/plain",
        source_name="NATO CCDCOE",
        reliability_score="4",
        tags="Russia,Ukraine,cyber, Russia",
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["tags"] == ["cyber", "energy", "russia", "ukraine"]
    assert payload["generated_tags"] == ["energy"]

    manifest_files = list((Path(settings.archive_root) / "metadata").glob("**/*.json"))
    assert len(manifest_files) == 1
    manifest = json.loads(manifest_files[0].read_text())
    assert manifest["document_id"] == payload["document_id"]
    assert manifest["source_name"] == "NATO CCDCOE"
    assert manifest["content_hash_sha256"] == hashlib.sha256(content).hexdigest()
    assert manifest["archive_path"] == payload["archive_path"]

    source_response = client.get(f"/sources/{payload['created_source_id']}")
    assert source_response.status_code == 200
    assert source_response.json()["reliability_score"] == 4


def test_document_detail_returns_source_tags_and_archive_summary(
    ingestion_client,
) -> None:
    client, _ = ingestion_client
    response = upload(
        client,
        "detail.txt",
        b"Detail response text.",
        "text/plain",
        tags="archive, provenance",
    )
    document_id = response.json()["document_id"]

    detail_response = client.get(f"/documents/{document_id}")

    assert detail_response.status_code == 200
    payload = detail_response.json()
    assert payload["source"]["name"] == "Manual Upload"
    assert [tag["name"] for tag in payload["tags"]] == ["archive", "provenance"]
    assert payload["archive_status"]["archive_exists"] is True
    assert payload["archive_status"]["hash_matches"] is True
    assert payload["text_length"] == len("Detail response text.")


def test_archive_status_endpoint_detects_file_tampering(ingestion_client) -> None:
    client, _ = ingestion_client
    response = upload(client, "status.txt", b"Original bytes.", "text/plain")
    document_id = response.json()["document_id"]
    archive_path = Path(response.json()["archive_path"])

    status_response = client.get(f"/documents/{document_id}/archive-status")
    assert status_response.status_code == 200
    assert status_response.json()["hash_matches"] is True

    archive_path.write_bytes(b"Changed bytes.")
    changed_response = client.get(f"/documents/{document_id}/archive-status")
    assert changed_response.status_code == 200
    assert changed_response.json()["archive_exists"] is True
    assert changed_response.json()["hash_matches"] is False


def test_duplicate_upload_logs_duplicate_without_new_archive(ingestion_client) -> None:
    client, _ = ingestion_client
    content = b"Duplicate log coverage."
    first_response = upload(client, "dup-log.txt", content, "text/plain")
    second_response = upload(client, "dup-log.txt", content, "text/plain")
    document_id = UUID(first_response.json()["document_id"])

    assert second_response.json()["duplicate"] is True

    async def duplicate_steps() -> set[str]:
        async for session in app.dependency_overrides[get_db]():
            result = await session.execute(
                select(ProcessingLog.step_name).where(
                    ProcessingLog.document_id == document_id
                )
            )
            return set(result.scalars().all())
        raise AssertionError("database override did not yield a session")

    assert "duplicate_detected" in asyncio.run(duplicate_steps())


def test_document_metadata_update_replaces_tags_and_protects_fields(
    ingestion_client,
) -> None:
    client, settings = ingestion_client
    response = upload(
        client,
        "update.txt",
        b"Protected provenance fields.",
        "text/plain",
        tags="old",
    )
    payload = response.json()
    document_id = payload["document_id"]
    original_hash = payload["content_hash_sha256"]
    original_archive_path = payload["archive_path"]

    protected_response = client.patch(
        f"/documents/{document_id}",
        json={"content_hash_sha256": "b" * 64},
    )
    assert protected_response.status_code == 422

    update_response = client.patch(
        f"/documents/{document_id}",
        json={
            "title": "Updated Public Report",
            "country": "Ukraine",
            "tags": ["new, archive", "new"],
        },
    )

    assert update_response.status_code == 200
    updated = update_response.json()
    assert updated["title"] == "Updated Public Report"
    assert updated["country"] == "Ukraine"
    assert updated["content_hash_sha256"] == original_hash
    assert updated["archive_path"] == original_archive_path
    assert [tag["name"] for tag in updated["tags"]] == ["archive", "new"]

    manifest_file = next((Path(settings.archive_root) / "metadata").glob("**/*.json"))
    manifest = json.loads(manifest_file.read_text())
    assert manifest["title"] == "Updated Public Report"


def test_source_reliability_score_create_and_update(ingestion_client) -> None:
    client, _ = ingestion_client

    create_response = client.post(
        "/sources",
        json={
            "name": "Example Source",
            "source_type": "publication",
            "homepage_url": "https://example.org",
            "reliability_score": 3,
        },
    )
    assert create_response.status_code == 200
    source_id = create_response.json()["id"]
    assert create_response.json()["reliability_score"] == 3

    update_response = client.patch(
        f"/sources/{source_id}",
        json={"reliability_score": 4, "notes": "Analyst-controlled score."},
    )
    assert update_response.status_code == 200
    assert update_response.json()["reliability_score"] == 4

    list_response = client.get("/sources")
    assert list_response.status_code == 200
    assert any(source["id"] == source_id for source in list_response.json())


def test_archive_status_service_reports_missing_file(ingestion_client) -> None:
    client, settings = ingestion_client
    response = upload(client, "missing.txt", b"Missing later.", "text/plain")
    archive_path = Path(response.json()["archive_path"])
    archive_path.unlink()
    document_id = UUID(response.json()["document_id"])

    async def inspect_status():
        async for session in app.dependency_overrides[get_db]():
            document = await session.get(Document, document_id)
            return archive_status(document, settings)
        raise AssertionError("database override did not yield a session")

    status = asyncio.run(inspect_status())
    assert status.archive_exists is False
    assert status.current_sha256 is None


def test_metadata_suggestion_title_fallback_and_user_title_priority() -> None:
    fallback = suggest_document_metadata(
        title=None,
        filename="russian_cyber_operations_ukraine.pdf",
        extracted_text=None,
        existing_metadata={},
    )
    preserved = suggest_document_metadata(
        title="Analyst Supplied Title",
        filename="report_final_v3.pdf",
        extracted_text="# Better Looking Heading\nBody",
        existing_metadata={"title": "Analyst Supplied Title"},
    )

    assert fallback.title is not None
    assert fallback.title.value == "Russian Cyber Operations Ukraine"
    assert preserved.title is not None
    assert preserved.title.value == "Analyst Supplied Title"


def test_tag_suggestion_detects_obvious_filename_title_and_text_terms() -> None:
    suggestions = suggest_tags(
        title="Russian Cyber Operations Against Ukraine",
        filename="nato_energy_report.pdf",
        extracted_text=(
            "Russian-linked cyber activity targeted Ukrainian energy infrastructure. "
            "Malware and phishing were observed near the power grid."
        ),
    )
    suggested = {suggestion.name: suggestion for suggestion in suggestions}

    assert suggested["russia"].confidence == "high"
    assert suggested["ukraine"].confidence == "high"
    assert suggested["cyber"].confidence == "high"
    assert suggested["energy"].confidence == "high"
    assert suggested["nato"].confidence == "high"


def test_suggest_metadata_endpoint_can_persist_tags(ingestion_client) -> None:
    client, _ = ingestion_client
    response = upload(
        client,
        "russian_cyber_ukraine.txt",
        b"Russian cyber activity targeted Ukrainian energy infrastructure.",
        "text/plain",
        title="Cyber Activity",
        tags="manual",
    )
    document_id = response.json()["document_id"]

    suggestion_response = client.post(
        f"/documents/{document_id}/suggest-metadata?persist=true"
    )
    detail_response = client.get(f"/documents/{document_id}")

    assert suggestion_response.status_code == 200
    payload = suggestion_response.json()
    assert payload["persisted_tags"]
    detail_tags = {tag["name"] for tag in detail_response.json()["tags"]}
    assert {"manual", "russia", "ukraine", "cyber", "energy"}.issubset(detail_tags)


def test_build_search_document_returns_normalized_object(ingestion_client) -> None:
    client, _ = ingestion_client
    response = upload(
        client,
        "search-doc.txt",
        b"Russian cyber activity targeted energy infrastructure.",
        "text/plain",
        title="Searchable Report",
        source_name="NATO CCDCOE",
        tags="Russia, cyber",
    )
    document_id = UUID(response.json()["document_id"])

    async def inspect_search_document():
        async for session in app.dependency_overrides[get_db]():
            return await build_search_document(document_id, session)
        raise AssertionError("database override did not yield a session")

    search_document = asyncio.run(inspect_search_document())
    assert search_document is not None
    assert search_document["document_id"] == str(document_id)
    assert search_document["title"] == "Searchable Report"
    assert search_document["source_name"] == "NATO CCDCOE"
    assert "cyber" in search_document["tags"]
    assert "energy infrastructure" in search_document["text"]


def test_opensearch_index_mapping_contains_required_fields() -> None:
    properties = DOCUMENT_INDEX_BODY["mappings"]["properties"]
    for field_name in {
        "document_id",
        "title",
        "source_name",
        "document_type",
        "publication_date",
        "collection_date",
        "language",
        "country",
        "region",
        "tags",
        "content_hash_sha256",
        "processing_status",
        "text",
    }:
        assert field_name in properties


def test_search_endpoint_uses_postgres_fallback_with_filters_and_snippets(
    ingestion_client,
) -> None:
    client, _ = ingestion_client
    upload(
        client,
        "russia-energy.txt",
        b"Russian-linked cyber activity targeted Ukrainian energy infrastructure.",
        "text/plain",
        title="Russian Cyber Operations Against Ukraine",
        source_name="NATO CCDCOE",
        document_type="report",
        region="Eastern Europe",
        language="en",
        tags="cyber,energy",
    )
    upload(
        client,
        "unrelated.txt",
        b"Agricultural production note.",
        "text/plain",
        title="Agriculture Note",
        region="Western Europe",
        language="en",
        tags="agriculture",
    )

    response = client.get(
        "/search",
        params={
            "q": "Russian cyber Ukraine",
            "tags": "cyber,energy",
            "region": "Eastern Europe",
            "language": "en",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["backend"] == "postgres"
    assert payload["total"] == 1
    result = payload["results"][0]
    assert result["title"] == "Russian Cyber Operations Against Ukraine"
    assert result["source_name"] == "NATO CCDCOE"
    assert "cyber" in result["tags"]
    assert "Russian-linked cyber activity" in result["snippet"]
    assert result["score"] > 0


def test_search_missing_opensearch_index_uses_quiet_postgres_fallback(
    ingestion_client,
    monkeypatch,
) -> None:
    client, settings = ingestion_client
    upload(
        client,
        "missing-index.txt",
        b"Russian cyber activity targeted energy infrastructure.",
        "text/plain",
        title="Indexed Later",
        tags="cyber",
    )
    settings.opensearch_enabled = True

    async def missing_index_search(**_kwargs):
        raise OpenSearchIndexMissing("trace_documents index has not been created yet")

    monkeypatch.setattr(search_api, "search_documents", missing_index_search)

    response = client.get("/search", params={"q": "cyber"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["backend"] == "postgres"
    assert payload["warning"] is None
    assert payload["total"] == 1
    assert payload["results"][0]["title"] == "Indexed Later"


def test_analyst_note_endpoints_and_fallback_note_search(ingestion_client) -> None:
    client, _ = ingestion_client
    response = upload(
        client,
        "note-search.txt",
        b"Public document body.",
        "text/plain",
        title="Document With Note",
    )
    document_id = response.json()["document_id"]

    create_response = client.post(
        f"/documents/{document_id}/notes",
        json={
            "title": "Analyst observation",
            "body": "Mentions Ukrainian energy infrastructure.",
            "note_type": "observation",
            "confidence": "possible",
        },
    )
    assert create_response.status_code == 200
    note_id = create_response.json()["id"]

    list_response = client.get(f"/documents/{document_id}/notes")
    search_response = client.get("/search", params={"q": "Ukrainian energy"})
    patch_response = client.patch(
        f"/notes/{note_id}",
        json={"confidence": "probable"},
    )
    delete_response = client.delete(f"/notes/{note_id}")

    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    assert search_response.status_code == 200
    assert search_response.json()["total"] == 1
    assert patch_response.status_code == 200
    assert patch_response.json()["confidence"] == "probable"
    assert delete_response.status_code == 200
