"""Search API routes."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db.session import get_db
from app.schemas import SearchResponse
from app.services.opensearch_service import (
    OpenSearchIndexMissing,
    OpenSearchUnavailable,
    SearchFilters,
    search_documents,
)
from app.services.search_service import fallback_search_documents
from app.services.tag_service import normalize_tag_names

router = APIRouter(tags=["search"])


@router.get("/search", response_model=SearchResponse)
async def search(
    q: Annotated[str, Query(min_length=1)],
    source_id: uuid.UUID | None = None,
    source_name: str | None = None,
    document_type: str | None = None,
    country: str | None = None,
    region: str | None = None,
    language: str | None = None,
    tags: str | None = None,
    publication_date_from: str | None = None,
    publication_date_to: str | None = None,
    collection_date_from: str | None = None,
    collection_date_to: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SearchResponse:
    """Search documents with OpenSearch and PostgreSQL fallback."""
    filters = SearchFilters(
        source_id=source_id,
        source_name=source_name,
        document_type=document_type,
        country=country,
        region=region,
        language=language,
        tags=normalize_tag_names([tags]) if tags else [],
        publication_date_from=publication_date_from,
        publication_date_to=publication_date_to,
        collection_date_from=collection_date_from,
        collection_date_to=collection_date_to,
    )
    try:
        payload = await search_documents(
            query=q,
            filters=filters,
            limit=limit,
            offset=offset,
            settings=settings,
        )
    except OpenSearchIndexMissing:
        payload = await fallback_search_documents(
            query=q,
            filters=filters,
            limit=limit,
            offset=offset,
            session=session,
            warning=None,
        )
    except OpenSearchUnavailable as exc:
        payload = await fallback_search_documents(
            query=q,
            filters=filters,
            limit=limit,
            offset=offset,
            session=session,
            warning=str(exc),
        )
    except Exception as exc:  # noqa: BLE001
        payload = await fallback_search_documents(
            query=q,
            filters=filters,
            limit=limit,
            offset=offset,
            session=session,
            warning=f"OpenSearch unavailable; used PostgreSQL fallback: {exc}",
        )
    return SearchResponse.model_validate(payload)
