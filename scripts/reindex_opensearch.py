#!/usr/bin/env python
"""Rebuild the TRACE OpenSearch documents index from PostgreSQL."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
API_ROOT = REPO_ROOT / "apps" / "api"
sys.path.insert(0, str(API_ROOT))

from app.config import get_settings  # noqa: E402
from app.db.session import AsyncSessionLocal  # noqa: E402
from app.services.opensearch_service import (  # noqa: E402
    OpenSearchUnavailable,
    reindex_all_documents,
)


async def main() -> int:
    """Run OpenSearch reindexing and print a small summary."""
    settings = get_settings()
    try:
        async with AsyncSessionLocal() as session:
            counts = await reindex_all_documents(session, settings)
    except OpenSearchUnavailable as exc:
        print(f"OpenSearch unavailable: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"Reindex failed: {exc}", file=sys.stderr)
        return 1

    print(f"total={counts['total']}")
    print(f"indexed={counts['indexed']}")
    print(f"skipped={counts['skipped']}")
    print(f"failed={counts['failed']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
