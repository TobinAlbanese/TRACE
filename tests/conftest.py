"""Shared pytest fixtures."""

import os
from collections.abc import Generator

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from app.config import Settings

# Import models so metadata is populated.
from app.models import (  # noqa: F401
    AnalystNote,
    Document,
    DocumentTag,
    DocumentText,
    ProcessingLog,
    Source,
    Tag,
)

EXPECTED_TABLES = {
    "sources",
    "documents",
    "document_texts",
    "analyst_notes",
    "tags",
    "document_tags",
    "processing_logs",
}


@pytest.fixture
def settings() -> Settings:
    """Return settings using test defaults."""
    return Settings(
        postgres_db=os.getenv("POSTGRES_DB", "trace_research"),
        postgres_user=os.getenv("POSTGRES_USER", "trace"),
        postgres_password=os.getenv("POSTGRES_PASSWORD", "trace_dev_password"),
        postgres_host=os.getenv("POSTGRES_HOST", "localhost"),
        postgres_port=int(os.getenv("POSTGRES_PORT", "5432")),
    )


@pytest.fixture
def sync_engine(settings: Settings) -> Generator[Engine, None, None]:
    """Provide a sync SQLAlchemy engine; skip if PostgreSQL is unavailable."""
    engine = create_engine(settings.sync_database_url, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"PostgreSQL not available: {exc}")
    yield engine
    engine.dispose()
