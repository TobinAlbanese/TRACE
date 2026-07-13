"""Initial Step 1 schema — sources, documents, notes, tags, processing logs.

Revision ID: 001_initial_step1
Revises:
Create Date: 2026-07-09

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001_initial_step1"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

source_type_enum = postgresql.ENUM(
    "website",
    "publication",
    "dataset",
    "manual",
    "api",
    "rss",
    name="source_type",
    create_type=False,
)
document_type_enum = postgresql.ENUM(
    "report",
    "article",
    "book",
    "web_page",
    "court_record",
    "government_publication",
    "dataset",
    "pdf",
    "html",
    "text",
    "image",
    "audio",
    "video",
    "other",
    name="document_type",
    create_type=False,
)
processing_status_enum = postgresql.ENUM(
    "pending",
    "processing",
    "indexed",
    "failed",
    name="processing_status",
    create_type=False,
)
extraction_method_enum = postgresql.ENUM(
    "manual_upload",
    "collector",
    "import",
    "ocr",
    "pdf_extract",
    "html_extract",
    "text_extract",
    name="extraction_method",
    create_type=False,
)
note_type_enum = postgresql.ENUM(
    "observation",
    "assessment",
    "gap",
    "hypothesis",
    name="note_type",
    create_type=False,
)
confidence_level_enum = postgresql.ENUM(
    "confirmed",
    "probable",
    "possible",
    "speculative",
    name="confidence_level",
    create_type=False,
)
processing_log_status_enum = postgresql.ENUM(
    "started",
    "completed",
    "failed",
    name="processing_log_status",
    create_type=False,
)


def upgrade() -> None:
    source_type_enum.create(op.get_bind(), checkfirst=True)
    document_type_enum.create(op.get_bind(), checkfirst=True)
    processing_status_enum.create(op.get_bind(), checkfirst=True)
    extraction_method_enum.create(op.get_bind(), checkfirst=True)
    note_type_enum.create(op.get_bind(), checkfirst=True)
    confidence_level_enum.create(op.get_bind(), checkfirst=True)
    processing_log_status_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("source_type", source_type_enum, nullable=False),
        sa.Column("homepage_url", sa.String(length=2048), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("country", sa.String(length=100), nullable=True),
        sa.Column("region", sa.String(length=100), nullable=True),
        sa.Column("language", sa.String(length=10), nullable=True),
        sa.Column("reliability_score", sa.SmallInteger(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sources_name", "sources", ["name"], unique=False)
    op.create_index("ix_sources_source_type", "sources", ["source_type"], unique=False)

    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("author", sa.String(length=500), nullable=True),
        sa.Column("publisher", sa.String(length=500), nullable=True),
        sa.Column("url", sa.String(length=2048), nullable=True),
        sa.Column("document_type", document_type_enum, nullable=False),
        sa.Column("publication_date", sa.Date(), nullable=True),
        sa.Column("collection_date", sa.DateTime(timezone=False), nullable=False),
        sa.Column("language", sa.String(length=10), nullable=True),
        sa.Column("country", sa.String(length=100), nullable=True),
        sa.Column("region", sa.String(length=100), nullable=True),
        sa.Column("archive_path", sa.String(length=1024), nullable=True),
        sa.Column("original_filename", sa.String(length=500), nullable=True),
        sa.Column("content_hash_sha256", sa.String(length=64), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("mime_type", sa.String(length=255), nullable=True),
        sa.Column(
            "processing_status",
            processing_status_enum,
            nullable=False,
            server_default="pending",
        ),
        sa.Column("extraction_method", extraction_method_enum, nullable=False),
        sa.Column("is_duplicate", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("duplicate_of_document_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["duplicate_of_document_id"], ["documents.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["source_id"], ["sources.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_documents_collection_date", "documents", ["collection_date"], unique=False)
    op.create_index("ix_documents_content_hash_sha256", "documents", ["content_hash_sha256"], unique=False)
    op.create_index("ix_documents_processing_status", "documents", ["processing_status"], unique=False)
    op.create_index("ix_documents_publication_date", "documents", ["publication_date"], unique=False)
    op.create_index("ix_documents_source_id", "documents", ["source_id"], unique=False)
    op.create_index(
        "uq_documents_content_hash_canonical",
        "documents",
        ["content_hash_sha256"],
        unique=True,
        postgresql_where=sa.text("is_duplicate IS FALSE"),
    )

    op.create_table(
        "tags",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_tags_name"),
    )
    op.create_index("ix_tags_name", "tags", ["name"], unique=False)

    op.create_table(
        "analyst_notes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("note_type", note_type_enum, nullable=False),
        sa.Column("confidence", confidence_level_enum, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_analyst_notes_document_id", "analyst_notes", ["document_id"], unique=False)

    op.create_table(
        "document_tags",
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tag_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tag_id"], ["tags.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("document_id", "tag_id"),
    )
    op.create_index("ix_document_tags_document_id", "document_tags", ["document_id"], unique=False)
    op.create_index("ix_document_tags_tag_id", "document_tags", ["tag_id"], unique=False)

    op.create_table(
        "document_texts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("full_text", sa.Text(), nullable=True),
        sa.Column("cleaned_text", sa.Text(), nullable=True),
        sa.Column("text_length", sa.Integer(), nullable=True),
        sa.Column("language_detected", sa.String(length=10), nullable=True),
        sa.Column("extraction_method", extraction_method_enum, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_id", name="uq_document_texts_document_id"),
    )
    op.create_index("ix_document_texts_document_id", "document_texts", ["document_id"], unique=False)

    op.create_table(
        "processing_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("step_name", sa.String(length=100), nullable=False),
        sa.Column("status", processing_log_status_enum, nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("error_details", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=False), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=False), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=False),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_processing_logs_document_id", "processing_logs", ["document_id"], unique=False)
    op.create_index("ix_processing_logs_status", "processing_logs", ["status"], unique=False)
    op.create_index("ix_processing_logs_step_name", "processing_logs", ["step_name"], unique=False)


def downgrade() -> None:
    op.drop_table("processing_logs")
    op.drop_table("document_texts")
    op.drop_table("document_tags")
    op.drop_table("analyst_notes")
    op.drop_table("tags")
    op.drop_table("documents")
    op.drop_table("sources")

    processing_log_status_enum.drop(op.get_bind(), checkfirst=True)
    confidence_level_enum.drop(op.get_bind(), checkfirst=True)
    note_type_enum.drop(op.get_bind(), checkfirst=True)
    extraction_method_enum.drop(op.get_bind(), checkfirst=True)
    processing_status_enum.drop(op.get_bind(), checkfirst=True)
    document_type_enum.drop(op.get_bind(), checkfirst=True)
    source_type_enum.drop(op.get_bind(), checkfirst=True)
