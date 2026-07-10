"""Tests for Stage 2 manual document ingestion."""

from __future__ import annotations

import asyncio
import hashlib
from collections.abc import AsyncGenerator, Generator
from io import BytesIO
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import Document, DocumentText, ProcessingLog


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

    archive_path = Path(payload["archive_path"])
    assert archive_path.exists()
    assert archive_path.read_bytes() == content
    assert archive_path.is_relative_to(Path(settings.archive_root) / "raw")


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
            return (
                document_count or 0,
                text_count or 0,
                log_count or 0,
                set(log_rows.scalars().all()),
            )
        raise AssertionError("database override did not yield a session")

    document_count, text_count, log_count, step_names = asyncio.run(inspect_database())
    assert document_count == 1
    assert text_count == 1
    assert log_count >= 5
    assert {"upload", "hash", "duplicate_check", "archive", "text_extraction"}.issubset(
        step_names
    )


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
    assert text_response.status_code == 200
    assert text_response.json()["full_text"] == "Retrieve this text."
