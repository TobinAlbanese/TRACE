"""Source metadata API routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import Source
from app.schemas import SourceCreate, SourceRead, SourceUpdate

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("", response_model=list[SourceRead])
async def list_sources(
    session: AsyncSession = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[Source]:
    """Return source metadata records."""
    result = await session.execute(
        select(Source).order_by(Source.name).limit(limit).offset(offset)
    )
    return list(result.scalars().all())


@router.get("/{source_id}", response_model=SourceRead)
async def get_source(
    source_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
) -> Source:
    """Return one source metadata record."""
    source = await session.get(Source, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found")
    return source


@router.post("", response_model=SourceRead)
async def create_source(
    payload: SourceCreate,
    session: AsyncSession = Depends(get_db),
) -> Source:
    """Create a source with analyst-controlled reliability metadata."""
    data = payload.model_dump()
    if data.get("homepage_url") is not None:
        data["homepage_url"] = str(data["homepage_url"])
    source = Source(**data)
    session.add(source)
    await session.commit()
    await session.refresh(source)
    return source


@router.patch("/{source_id}", response_model=SourceRead)
async def update_source(
    source_id: uuid.UUID,
    payload: SourceUpdate,
    session: AsyncSession = Depends(get_db),
) -> Source:
    """Update source metadata, including optional analyst reliability score."""
    source = await session.get(Source, source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found")

    data = payload.model_dump(exclude_unset=True)
    if data.get("homepage_url") is not None:
        data["homepage_url"] = str(data["homepage_url"])
    for key, value in data.items():
        setattr(source, key, value)
    await session.commit()
    await session.refresh(source)
    return source
