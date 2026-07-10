"""Shared enumeration types for database models."""

import enum
from typing import TypeVar

from sqlalchemy import Enum as SQLAlchemyEnum

EnumT = TypeVar("EnumT", bound=enum.Enum)


class SourceType(str, enum.Enum):
    WEBSITE = "website"
    PUBLICATION = "publication"
    DATASET = "dataset"
    MANUAL = "manual"
    API = "api"
    RSS = "rss"


class DocumentType(str, enum.Enum):
    REPORT = "report"
    ARTICLE = "article"
    BOOK = "book"
    WEB_PAGE = "web_page"
    COURT_RECORD = "court_record"
    GOVERNMENT_PUBLICATION = "government_publication"
    DATASET = "dataset"
    PDF = "pdf"
    HTML = "html"
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    OTHER = "other"


class ProcessingStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


class ExtractionMethod(str, enum.Enum):
    MANUAL_UPLOAD = "manual_upload"
    COLLECTOR = "collector"
    IMPORT = "import"
    OCR = "ocr"
    PDF_EXTRACT = "pdf_extract"
    HTML_EXTRACT = "html_extract"
    TEXT_EXTRACT = "text_extract"


class NoteType(str, enum.Enum):
    OBSERVATION = "observation"
    ASSESSMENT = "assessment"
    GAP = "gap"
    HYPOTHESIS = "hypothesis"


class ConfidenceLevel(str, enum.Enum):
    CONFIRMED = "confirmed"
    PROBABLE = "probable"
    POSSIBLE = "possible"
    SPECULATIVE = "speculative"


class ProcessingLogStatus(str, enum.Enum):
    STARTED = "started"
    COMPLETED = "completed"
    FAILED = "failed"


def enum_values(enum_class: type[EnumT]) -> list[str]:
    """Return database values for a string enum."""
    return [member.value for member in enum_class]


def postgres_enum(enum_class: type[EnumT], name: str) -> SQLAlchemyEnum:
    """Create a PostgreSQL enum type that stores enum values, not member names."""
    return SQLAlchemyEnum(
        enum_class,
        name=name,
        values_callable=enum_values,
        native_enum=True,
        validate_strings=True,
    )
