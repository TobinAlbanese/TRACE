"""Datetime helpers for database-safe UTC timestamps."""

from __future__ import annotations

from datetime import UTC, datetime


def utc_now_naive() -> datetime:
    """Return the current UTC time without tzinfo for naive DateTime columns."""
    return datetime.now(UTC).replace(tzinfo=None)
