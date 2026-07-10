"""Manual tag normalization and document attachment helpers."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, DocumentTag, Tag


def normalize_tag_names(raw_tags: list[str] | None) -> list[str]:
    """Normalize comma-separated or repeated form tags into unique names."""
    if not raw_tags:
        return []

    normalized: list[str] = []
    seen: set[str] = set()
    for raw_tag in raw_tags:
        for part in raw_tag.split(","):
            name = " ".join(part.strip().lower().split())
            if not name or name in seen:
                continue
            seen.add(name)
            normalized.append(name[:100])
    return normalized


async def get_or_create_tags(session: AsyncSession, tag_names: list[str]) -> list[Tag]:
    """Return existing tags by name, creating missing tags."""
    if not tag_names:
        return []

    result = await session.execute(select(Tag).where(Tag.name.in_(tag_names)))
    existing_tags = {tag.name: tag for tag in result.scalars().all()}

    tags: list[Tag] = []
    for tag_name in tag_names:
        tag = existing_tags.get(tag_name)
        if tag is None:
            tag = Tag(name=tag_name, description=None)
            session.add(tag)
            await session.flush()
            existing_tags[tag_name] = tag
        tags.append(tag)
    return tags


async def attach_tags_to_document(
    session: AsyncSession,
    document: Document,
    raw_tags: list[str] | None,
    *,
    replace: bool = False,
) -> list[Tag]:
    """Attach normalized tags to a document, optionally replacing existing tags."""
    tag_names = normalize_tag_names(raw_tags)
    if replace:
        await session.execute(
            delete(DocumentTag).where(DocumentTag.document_id == document.id)
        )
        await session.flush()

    tags = await get_or_create_tags(session, tag_names)
    if not tags:
        return []

    result = await session.execute(
        select(DocumentTag.tag_id).where(DocumentTag.document_id == document.id)
    )
    existing_tag_ids = set(result.scalars().all())
    for tag in tags:
        if tag.id in existing_tag_ids:
            continue
        session.add(DocumentTag(document_id=document.id, tag_id=tag.id))
    await session.flush()
    return tags
