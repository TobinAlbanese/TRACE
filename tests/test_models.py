"""Tests for SQLAlchemy model imports and metadata."""

from sqlalchemy import create_mock_engine

from app.db.base import Base
from app.models import (
    AnalystNote,
    Document,
    DocumentTag,
    DocumentText,
    ProcessingLog,
    Source,
    SourceType,
    Tag,
)


def test_all_models_importable() -> None:
    """All Step 1 models should import without error."""
    models = [
        Source,
        Document,
        DocumentText,
        AnalystNote,
        Tag,
        DocumentTag,
        ProcessingLog,
    ]
    assert len(models) == 7


def test_metadata_contains_step1_tables() -> None:
    """Base metadata should register all Step 1 tables."""
    table_names = set(Base.metadata.tables.keys())
    expected = {
        "sources",
        "documents",
        "document_texts",
        "analyst_notes",
        "tags",
        "document_tags",
        "processing_logs",
    }
    assert expected.issubset(table_names)


def test_source_table_columns() -> None:
    """Source model should expose required provenance-related columns."""
    columns = {col.name for col in Source.__table__.columns}
    assert "name" in columns
    assert "source_type" in columns
    assert "homepage_url" in columns
    assert "reliability_score" in columns


def test_document_table_columns() -> None:
    """Document model should expose required archive metadata columns."""
    columns = {col.name for col in Document.__table__.columns}
    assert "content_hash_sha256" in columns
    assert "archive_path" in columns
    assert "extraction_method" in columns
    assert "duplicate_of_document_id" in columns


def test_source_type_enum_uses_database_values() -> None:
    """Enum columns should store lowercase values matching the Alembic migration."""
    enum_type = Source.__table__.c.source_type.type
    assert enum_type.enums == [source_type.value for source_type in SourceType]


def test_tables_compile_for_postgres() -> None:
    """All Step 1 tables should compile to PostgreSQL DDL."""
    emitted_sql: list[str] = []

    def capture(sql, *_, **__) -> None:
        emitted_sql.append(str(sql.compile(dialect=engine.dialect)))

    engine = create_mock_engine("postgresql+psycopg2://", capture)
    Base.metadata.create_all(engine, checkfirst=False)

    ddl = "\n".join(emitted_sql)
    for table in {
        "sources",
        "documents",
        "document_texts",
        "analyst_notes",
        "tags",
        "document_tags",
        "processing_logs",
    }:
        assert f"CREATE TABLE {table}" in ddl
    assert "CREATE TYPE source_type AS ENUM ('website', 'publication'" in ddl
