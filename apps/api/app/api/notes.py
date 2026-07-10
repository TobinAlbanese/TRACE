"""Analyst note API routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import AnalystNote, Document
from app.schemas import AnalystNoteCreateForDocument, AnalystNoteRead, AnalystNoteUpdate

router = APIRouter(tags=["notes"])


@router.get("/documents/{document_id}/notes", response_model=list[AnalystNoteRead])
async def list_document_notes(
    document_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
) -> list[AnalystNote]:
    """Return analyst notes attached to one document."""
    if await session.get(Document, document_id) is None:
        raise HTTPException(status_code=404, detail="Document not found")
    result = await session.execute(
        select(AnalystNote)
        .where(AnalystNote.document_id == document_id)
        .order_by(AnalystNote.created_at.desc())
    )
    return list(result.scalars().all())


@router.post("/documents/{document_id}/notes", response_model=AnalystNoteRead)
async def create_document_note(
    document_id: uuid.UUID,
    payload: AnalystNoteCreateForDocument,
    session: AsyncSession = Depends(get_db),
) -> AnalystNote:
    """Create a human analyst note linked to a document."""
    if await session.get(Document, document_id) is None:
        raise HTTPException(status_code=404, detail="Document not found")
    note = AnalystNote(document_id=document_id, **payload.model_dump())
    session.add(note)
    await session.commit()
    await session.refresh(note)
    return note


@router.patch("/notes/{note_id}", response_model=AnalystNoteRead)
async def update_note(
    note_id: uuid.UUID,
    payload: AnalystNoteUpdate,
    session: AsyncSession = Depends(get_db),
) -> AnalystNote:
    """Update a human analyst note."""
    note = await session.get(AnalystNote, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(note, key, value)
    await session.commit()
    await session.refresh(note)
    return note


@router.delete("/notes/{note_id}")
async def delete_note(
    note_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Delete an analyst note. This does not delete source evidence."""
    note = await session.get(AnalystNote, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    await session.delete(note)
    await session.commit()
    return {"status": "deleted", "note_id": str(note_id)}
