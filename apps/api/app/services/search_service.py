"""PostgreSQL fallback search and snippet generation."""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Document
from app.services.opensearch_service import SearchFilters


async def fallback_search_documents(
    *,
    query: str,
    filters: SearchFilters,
    limit: int,
    offset: int,
    session: AsyncSession,
    warning: str | None = None,
) -> dict[str, Any]:
    """Search PostgreSQL records when OpenSearch is unavailable."""
    result = await session.execute(
        select(Document)
        .options(
            selectinload(Document.source),
            selectinload(Document.document_text),
            selectinload(Document.tags),
            selectinload(Document.analyst_notes),
        )
        .order_by(Document.collection_date.desc())
    )
    documents = list(result.scalars().all())
    terms = _query_terms(query)
    matched = [
        _document_to_result(document, terms)
        for document in documents
        if _passes_filters(document, filters) and _matches_query(document, terms)
    ]
    matched.sort(key=lambda item: item["score"], reverse=True)
    return {
        "query": query,
        "total": len(matched),
        "limit": limit,
        "offset": offset,
        "backend": "postgres",
        "results": matched[offset : offset + limit],
        "warning": warning,
    }


def make_snippet(text: str, terms: list[str], *, window: int = 120) -> str:
    """Return a short snippet around the first query-term match."""
    compact_text = " ".join(text.split())
    if not compact_text:
        return ""
    lower_text = compact_text.lower()
    for term in terms:
        index = lower_text.find(term.lower())
        if index >= 0:
            start = max(index - window // 2, 0)
            end = min(index + len(term) + window // 2, len(compact_text))
            prefix = "..." if start > 0 else ""
            suffix = "..." if end < len(compact_text) else ""
            return f"{prefix}{compact_text[start:end]}{suffix}"
    return compact_text[:250]


def _document_to_result(document: Document, terms: list[str]) -> dict[str, Any]:
    searchable = _searchable_fields(document)
    matched_fields = [
        field_name
        for field_name, value in searchable.items()
        if any(term in value.lower() for term in terms)
    ]
    score = _score_document(searchable, terms)
    text = searchable.get("text", "")
    return {
        "document_id": document.id,
        "title": document.title,
        "source_name": document.source.name if document.source else None,
        "publication_date": document.publication_date,
        "collection_date": document.collection_date,
        "document_type": document.document_type,
        "country": document.country,
        "region": document.region,
        "language": document.language,
        "tags": sorted(tag.name for tag in document.tags),
        "snippet": make_snippet(text or document.title, terms),
        "matched_fields": matched_fields,
        "score": score,
        "processing_status": document.processing_status,
    }


def _searchable_fields(document: Document) -> dict[str, str]:
    text = ""
    if document.document_text is not None:
        text = (
            document.document_text.cleaned_text
            or document.document_text.full_text
            or ""
        )
    notes = "\n".join(
        f"{note.title or ''}\n{note.body}".strip() for note in document.analyst_notes
    )
    return {
        "title": document.title or "",
        "source_name": document.source.name if document.source else "",
        "country": document.country or "",
        "region": document.region or "",
        "document_type": document.document_type.value,
        "tags": " ".join(tag.name for tag in document.tags),
        "text": f"{text}\n{notes}".strip(),
    }


def _score_document(fields: dict[str, str], terms: list[str]) -> float:
    weights = {
        "title": 4.0,
        "tags": 3.0,
        "source_name": 2.0,
        "country": 2.0,
        "region": 2.0,
        "document_type": 2.0,
        "text": 1.0,
    }
    score = 0.0
    for field_name, value in fields.items():
        lowered = value.lower()
        score += weights.get(field_name, 1.0) * sum(
            lowered.count(term) for term in terms
        )
    return score


def _matches_query(document: Document, terms: list[str]) -> bool:
    if not terms:
        return True
    haystack = "\n".join(_searchable_fields(document).values()).lower()
    return all(term in haystack for term in terms)


def _passes_filters(document: Document, filters: SearchFilters) -> bool:
    if filters.source_id and document.source_id != filters.source_id:
        return False
    if filters.source_name and (
        not document.source
        or filters.source_name.lower() not in document.source.name.lower()
    ):
        return False
    if filters.document_type and document.document_type.value != filters.document_type:
        return False
    if filters.country and (document.country or "").lower() != filters.country.lower():
        return False
    if filters.region and (document.region or "").lower() != filters.region.lower():
        return False
    if (
        filters.language
        and (document.language or "").lower() != filters.language.lower()
    ):
        return False
    tag_names = {tag.name for tag in document.tags}
    if filters.tags and not set(filters.tags).issubset(tag_names):
        return False
    if filters.publication_date_from and (
        document.publication_date is None
        or document.publication_date.isoformat() < filters.publication_date_from
    ):
        return False
    if filters.publication_date_to and (
        document.publication_date is None
        or document.publication_date.isoformat() > filters.publication_date_to
    ):
        return False
    if (
        filters.collection_date_from
        and document.collection_date.isoformat() < filters.collection_date_from
    ):
        return False
    if (
        filters.collection_date_to
        and document.collection_date.isoformat() > filters.collection_date_to
    ):
        return False
    return True


def _query_terms(query: str) -> list[str]:
    return [term.lower() for term in re.findall(r"[\w/-]+", query) if term.strip()]
