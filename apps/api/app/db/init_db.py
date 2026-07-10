"""Database initialization helpers."""

from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.base import Base

# Import models so they register with Base.metadata before create_all.
from app.models import (  # noqa: F401
    AnalystNote,
    Document,
    DocumentTag,
    DocumentText,
    ProcessingLog,
    Source,
    Tag,
)


async def init_db(engine: AsyncEngine) -> None:
    """Create all tables defined in SQLAlchemy metadata."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
