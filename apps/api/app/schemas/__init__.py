"""Pydantic request/response schemas."""

from app.schemas.analyst_note import (
    AnalystNoteCreate,
    AnalystNoteCreateForDocument,
    AnalystNoteRead,
    AnalystNoteUpdate,
)
from app.schemas.document import (
    ArchiveStatusResponse,
    DocumentCreate,
    DocumentDetail,
    DocumentMetadataUpdate,
    DocumentRead,
    DocumentUpdate,
    DocumentUploadResponse,
)
from app.schemas.metadata_suggestion import (
    MetadataSuggestionItem,
    MetadataSuggestionRead,
    MetadataSuggestionResponse,
    TagSuggestionRead,
)
from app.schemas.document_text import (
    DocumentTextCreate,
    DocumentTextRead,
    DocumentTextUpdate,
)
from app.schemas.processing_log import (
    ProcessingLogCreate,
    ProcessingLogRead,
    ProcessingLogUpdate,
)
from app.schemas.source import SourceCreate, SourceRead, SourceUpdate
from app.schemas.search import SearchResponse, SearchResult
from app.schemas.tag import TagCreate, TagRead, TagUpdate

__all__ = [
    "AnalystNoteCreate",
    "AnalystNoteCreateForDocument",
    "AnalystNoteRead",
    "AnalystNoteUpdate",
    "ArchiveStatusResponse",
    "DocumentCreate",
    "DocumentDetail",
    "DocumentMetadataUpdate",
    "DocumentRead",
    "DocumentUpdate",
    "DocumentUploadResponse",
    "DocumentTextCreate",
    "DocumentTextRead",
    "DocumentTextUpdate",
    "MetadataSuggestionItem",
    "MetadataSuggestionRead",
    "MetadataSuggestionResponse",
    "ProcessingLogCreate",
    "ProcessingLogRead",
    "ProcessingLogUpdate",
    "SearchResponse",
    "SearchResult",
    "SourceCreate",
    "SourceRead",
    "SourceUpdate",
    "TagCreate",
    "TagRead",
    "TagUpdate",
    "TagSuggestionRead",
]
