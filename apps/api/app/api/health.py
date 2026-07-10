"""Health check API routes."""

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Return API health status."""
    return {"status": "ok", "version": "0.1.0"}
