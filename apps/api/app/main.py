"""FastAPI application entry point."""

from fastapi import FastAPI

from app.api.documents import router as documents_router
from app.api.health import router as health_router
from app.api.notes import router as notes_router
from app.api.search import router as search_router
from app.api.sources import router as sources_router

app = FastAPI(
    title="TRACE API",
    description="Local-first public-source intelligence research platform",
    version="0.1.0",
)

app.include_router(health_router)
app.include_router(documents_router)
app.include_router(sources_router)
app.include_router(search_router)
app.include_router(notes_router)
