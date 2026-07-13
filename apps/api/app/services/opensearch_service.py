"""OpenSearch indexing and search helpers.

PostgreSQL remains the source of truth. OpenSearch failures must never prevent
document preservation or metadata writes.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.models import Document
from app.services.search_document_builder import build_search_document


class OpenSearchUnavailable(Exception):
    """Raised when OpenSearch is disabled, missing, or unreachable."""


class OpenSearchIndexMissing(OpenSearchUnavailable):
    """Raised when the OpenSearch document index has not been created yet."""


DOCUMENT_INDEX_BODY: dict[str, Any] = {
    "settings": {
        "index": {
            "number_of_shards": 1,
            "number_of_replicas": 0,
        }
    },
    "mappings": {
        "properties": {
            "document_id": {"type": "keyword"},
            "title": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
            "source_id": {"type": "keyword"},
            "source_name": {
                "type": "text",
                "fields": {"keyword": {"type": "keyword"}},
            },
            "author": {"type": "text"},
            "publisher": {"type": "text"},
            "url": {"type": "keyword"},
            "document_type": {"type": "keyword"},
            "publication_date": {"type": "date", "ignore_malformed": True},
            "collection_date": {"type": "date", "ignore_malformed": True},
            "language": {"type": "keyword"},
            "country": {"type": "keyword"},
            "region": {"type": "keyword"},
            "tags": {"type": "keyword"},
            "archive_path": {"type": "keyword"},
            "content_hash_sha256": {"type": "keyword"},
            "processing_status": {"type": "keyword"},
            "text": {"type": "text"},
            "text_length": {"type": "integer"},
            "created_at": {"type": "date", "ignore_malformed": True},
            "updated_at": {"type": "date", "ignore_malformed": True},
        }
    },
}


@dataclass(frozen=True)
class SearchFilters:
    """Filters shared by OpenSearch and PostgreSQL fallback search."""

    source_id: uuid.UUID | None = None
    source_name: str | None = None
    document_type: str | None = None
    country: str | None = None
    region: str | None = None
    language: str | None = None
    tags: list[str] = field(default_factory=list)
    publication_date_from: str | None = None
    publication_date_to: str | None = None
    collection_date_from: str | None = None
    collection_date_to: str | None = None


def get_opensearch_client(settings: Settings):
    """Return a configured OpenSearch client or raise a graceful error."""
    if not settings.opensearch_enabled:
        raise OpenSearchUnavailable("OpenSearch is disabled")
    try:
        from opensearchpy import OpenSearch
    except ImportError as exc:
        raise OpenSearchUnavailable("opensearch-py is not installed") from exc

    return OpenSearch(
        hosts=[settings.opensearch_url],
        use_ssl=settings.opensearch_url.startswith("https://"),
        verify_certs=False,
        timeout=2,
        max_retries=0,
        retry_on_timeout=False,
    )


async def ensure_documents_index(settings: Settings) -> None:
    """Create the documents index if it does not already exist."""
    client = get_opensearch_client(settings)
    index_name = settings.opensearch_index_documents
    if not client.indices.exists(index=index_name):
        client.indices.create(index=index_name, body=DOCUMENT_INDEX_BODY)


async def index_document(
    document_id: uuid.UUID,
    session: AsyncSession,
    settings: Settings,
) -> bool:
    """Build and index a document into OpenSearch."""
    await ensure_documents_index(settings)
    search_document = await build_search_document(document_id, session)
    if search_document is None:
        return False
    client = get_opensearch_client(settings)
    client.index(
        index=settings.opensearch_index_documents,
        id=str(document_id),
        body=search_document,
        refresh=True,
    )
    return True


async def delete_document_from_index(
    document_id: uuid.UUID,
    settings: Settings,
) -> None:
    """Delete a document from OpenSearch if present."""
    client = get_opensearch_client(settings)
    client.delete(
        index=settings.opensearch_index_documents,
        id=str(document_id),
        ignore=[404],
        refresh=True,
    )


async def reindex_all_documents(
    session: AsyncSession,
    settings: Settings,
) -> dict[str, int]:
    """Rebuild OpenSearch from PostgreSQL documents."""
    await ensure_documents_index(settings)
    result = await session.execute(select(Document.id))
    document_ids = list(result.scalars().all())
    counts = {"total": len(document_ids), "indexed": 0, "skipped": 0, "failed": 0}
    for document_id in document_ids:
        try:
            indexed = await index_document(document_id, session, settings)
        except Exception:  # noqa: BLE001
            counts["failed"] += 1
            continue
        if indexed:
            counts["indexed"] += 1
        else:
            counts["skipped"] += 1
    return counts


async def search_documents(
    *,
    query: str,
    filters: SearchFilters,
    limit: int,
    offset: int,
    settings: Settings,
) -> dict[str, Any]:
    """Search documents in OpenSearch and return compatible response data."""
    client = get_opensearch_client(settings)
    index_name = settings.opensearch_index_documents
    if not client.indices.exists(index=index_name):
        raise OpenSearchIndexMissing(
            f"OpenSearch index '{index_name}' has not been created yet"
        )
    body = _build_search_query(query, filters, limit, offset)
    response = client.search(index=index_name, body=body)
    hits = response.get("hits", {})
    total = hits.get("total", {})
    return {
        "query": query,
        "total": total.get("value", 0) if isinstance(total, dict) else total,
        "limit": limit,
        "offset": offset,
        "backend": "opensearch",
        "results": [_hit_to_result(hit) for hit in hits.get("hits", [])],
        "warning": None,
    }


def _build_search_query(
    query: str,
    filters: SearchFilters,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    filter_clauses = _filter_clauses(filters)
    return {
        "from": offset,
        "size": limit,
        "query": {
            "bool": {
                "must": [
                    {
                        "multi_match": {
                            "query": query,
                            "fields": [
                                "title^4",
                                "tags^3",
                                "source_name^2",
                                "country^2",
                                "region^2",
                                "document_type^2",
                                "text",
                            ],
                        }
                    }
                ],
                "filter": filter_clauses,
            }
        },
        "highlight": {
            "pre_tags": ["<mark>"],
            "post_tags": ["</mark>"],
            "fields": {
                "title": {},
                "text": {"fragment_size": 180, "number_of_fragments": 1},
            },
        },
    }


def _filter_clauses(filters: SearchFilters) -> list[dict[str, Any]]:
    clauses: list[dict[str, Any]] = []
    for field_name in [
        "document_type",
        "country",
        "region",
        "language",
        "source_name",
    ]:
        value = getattr(filters, field_name)
        if value:
            clauses.append({"term": {field_name: value}})
    if filters.source_id:
        clauses.append({"term": {"source_id": str(filters.source_id)}})
    if filters.tags:
        clauses.append({"terms": {"tags": filters.tags}})
    _add_range_filter(
        clauses,
        "publication_date",
        filters.publication_date_from,
        filters.publication_date_to,
    )
    _add_range_filter(
        clauses,
        "collection_date",
        filters.collection_date_from,
        filters.collection_date_to,
    )
    return clauses


def _add_range_filter(
    clauses: list[dict[str, Any]],
    field_name: str,
    start: str | None,
    end: str | None,
) -> None:
    if not start and not end:
        return
    body: dict[str, str] = {}
    if start:
        body["gte"] = start
    if end:
        body["lte"] = end
    clauses.append({"range": {field_name: body}})


def _hit_to_result(hit: dict[str, Any]) -> dict[str, Any]:
    source = hit.get("_source", {})
    highlights = hit.get("highlight", {})
    snippet = None
    matched_fields = list(highlights.keys())
    if "text" in highlights:
        snippet = highlights["text"][0]
    elif "title" in highlights:
        snippet = highlights["title"][0]
    return {
        "document_id": source.get("document_id"),
        "title": source.get("title"),
        "source_name": source.get("source_name"),
        "publication_date": source.get("publication_date"),
        "collection_date": source.get("collection_date"),
        "document_type": source.get("document_type"),
        "country": source.get("country"),
        "region": source.get("region"),
        "language": source.get("language"),
        "tags": source.get("tags") or [],
        "snippet": snippet,
        "matched_fields": matched_fields,
        "score": float(hit.get("_score") or 0.0),
        "processing_status": source.get("processing_status"),
    }
