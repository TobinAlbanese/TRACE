# TRACE

A local-first public-source intelligence research platform for academic research, OSINT organization, source archiving, entity extraction, timelines, relationship graphs, search, and AI-assisted briefing drafts.

## What This Is

TRACE helps analysts collect, archive, search, organize, and analyze **publicly available information** to support long-term research, evidence-backed writing, and structured intelligence analysis. It serves as a persistent analytical memory that builds structured knowledge from public sources over months and years.

Every document, entity, relationship, and AI-generated summary links back to original source evidence.

## What This Is Not

This platform is **not**:

- A hacking or intrusion tool
- A surveillance or stalking tool
- A private-data or leaked-data collector
- An automated intelligence judgment system
- A tool to bypass logins, paywalls, CAPTCHAs, or access controls

See [SOURCE_POLICY.md](./SOURCE_POLICY.md) for collection and provenance rules.

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend API | FastAPI, SQLAlchemy, Celery |
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| Primary database | PostgreSQL |
| Graph database | Neo4j |
| Full-text search | OpenSearch |
| Vector search | Qdrant |
| Cache / queue | Redis |
| Workers | Python services |
| Infrastructure | Docker Compose |

## Repository Structure

```
trace/
├── apps/
│   ├── api/          # FastAPI backend
│   └── web/          # Next.js frontend
├── services/         # Python worker services
├── packages/         # Shared TypeScript/Python packages
├── database/         # Schemas, migrations, DB configs
├── data/             # Local evidence archive (gitignored)
├── scripts/          # Dev and ops scripts
├── tests/            # Integration and e2e tests
└── docs/             # Additional documentation
```

See [ARCHITECTURE.md](./ARCHITECTURE.md) for system design and [PROJECT_BRIEF.md](./PROJECT_BRIEF.md) for the full project overview.

## First Milestone — Version 0.1

Focus: **manual document ingestion, evidence archive, metadata storage, document search, and analyst notes.**

No automated collectors. No entity extraction pipeline. No graph or timeline features yet.

See [ROADMAP.md](./ROADMAP.md) for the full development plan.

## Quick Start

### Prerequisites

- Docker Desktop
- Python 3.12+
- Node.js 20+
- Git

### Setup

```bash
# Clone and enter the repository
cd trace

# Copy environment template
cp .env.example .env

# Start infrastructure services
docker compose up -d

# Or start just OpenSearch for search testing
docker compose up -d opensearch
curl http://localhost:9200

# Backend
python -m venv .venv && source .venv/bin/activate
pip install -r apps/api/requirements.txt
uvicorn app.main:app --app-dir apps/api --reload

# Frontend (when implemented)
cd apps/web
npm install
npm run dev
```

From the repository root, tests can be run with:

```bash
./.venv/bin/python -m ruff check apps/api/app tests
./.venv/bin/python -m pytest
```

## Evidence Archive

TRACE preserves original uploaded evidence under `data/archive/`. This directory is gitignored and should never be committed.

| Path | Purpose |
|------|---------|
| `data/archive/raw/` | Original uploaded files, stored once by collection date |
| `data/archive/metadata/` | JSON sidecar manifests for local readability and backup |
| `data/archive/processed/` | Future processed outputs |
| `data/archive/ocr/` | Future OCR outputs |

Original files are stored by date and hash, not topic folders:

```text
data/archive/raw/YYYY/MM/DD/<document_id>_<sha256_short>_<safe_original_filename>
```

Topics, countries, regions, source details, tags, notes, and provenance live in PostgreSQL metadata. Physical folders do not encode meaning.

## Manual Document Upload API

Backend-only manual ingestion supports PDF, TXT, Markdown, and HTML files. Start the backend, then open FastAPI docs at `http://localhost:8000/docs` and use `POST /documents/upload`.

Example:

```bash
curl -X POST "http://localhost:8000/documents/upload" \
  -F "file=@example.pdf" \
  -F "title=Russian Cyber Operations Against Ukraine" \
  -F "source_name=NATO CCDCOE" \
  -F "document_type=report" \
  -F "publication_date=2024-01-01" \
  -F "region=Eastern Europe" \
  -F "language=en" \
  -F "tags=Russia,Ukraine,cyber,energy"
```

Check archive integrity without exposing arbitrary file access:

```bash
curl "http://localhost:8000/documents/<document_id>/archive-status"
```

Each successful upload writes database metadata, extracted text, processing logs, tags when supplied, and a JSON manifest under `data/archive/metadata/YYYY/MM/DD/<document_id>.json`. TRACE does not automatically validate legal rights to material; manual uploads should only contain lawful public-source documents.

Uploads also run conservative metadata and tag suggestions. User-provided metadata wins; TRACE only fills blanks and suggests descriptive tags from editable keyword rules. These suggestions are not intelligence conclusions.

## Search

PostgreSQL is the source of truth. OpenSearch is a rebuildable index used for fast search and highlighting. If OpenSearch is disabled or unavailable, TRACE falls back to PostgreSQL search so uploads and retrieval still work.

Example search:

```bash
curl "http://localhost:8000/search?q=Russia%20cyber%20Ukraine&tags=cyber,energy&region=Eastern%20Europe"
```

Rebuild OpenSearch from PostgreSQL:

```bash
./.venv/bin/python scripts/reindex_opensearch.py
```

Search results include title, source, dates, document type, country/region/language, tags, score, matched fields, processing status, and a snippet from OpenSearch highlighting or the PostgreSQL fallback snippet generator.

## Documentation

| Document | Purpose |
|----------|---------|
| [PROJECT_BRIEF.md](./PROJECT_BRIEF.md) | Executive summary and project philosophy |
| [ARCHITECTURE.md](./ARCHITECTURE.md) | System architecture and folder responsibilities |
| [DATA_MODEL.md](./DATA_MODEL.md) | Database design draft |
| [SOURCE_POLICY.md](./SOURCE_POLICY.md) | Data provenance and collection limits |
| [ROADMAP.md](./ROADMAP.md) | Development stages and milestones |
| [AGENTS.md](./AGENTS.md) | Rules for AI coding agents |
| [CLAUDE.md](./CLAUDE.md) | Agent context and conventions |

## License

TBD — academic and research use. Ensure compliance with source terms and applicable law.
