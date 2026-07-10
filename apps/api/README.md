# API — FastAPI Backend

Primary REST API for TRACE.

## Responsibilities (Version 0.1)

- Health check endpoint
- Manual document upload and ingestion
- Document metadata CRUD
- Full-text search proxy to OpenSearch
- Analyst notes CRUD

## Stack

- FastAPI
- SQLAlchemy 2.x (async)
- Pydantic v2
- Alembic migrations (via `database/migrations/`)

## Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API docs available at `http://localhost:8000/docs` when running.

## Status

Skeleton only — implementation begins in Version 0.1 milestone.
