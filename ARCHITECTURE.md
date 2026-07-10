# Architecture

## System Overview

```
Public Information Sources
        ↓
  Collection Layer          (services/collectors — future)
        ↓
  Evidence Archive          (data/archive/)
        ↓
  Processing Pipeline       (services/processors — future)
        ↓
  Structured Databases      (PostgreSQL, Neo4j, OpenSearch, Qdrant)
        ↓
  Entity Resolution         (services/processors — future)
        ↓
  Relationship Graph        (services/graph — future)
        ↓
  Timeline Engine           (services/timeline — future)
        ↓
  Geographic Visualization  (services/maps — future)
        ↓
  AI Briefing Assistant     (services/briefings — future)
        ↓
  Analyst Dashboard         (apps/web)
```

Version 0.1 implements only the bottom three layers in minimal form: archive, PostgreSQL metadata, OpenSearch search, and a basic API + web shell.

---

## Monorepo Layout

### `apps/`

| Path | Responsibility |
|------|----------------|
| `apps/api/` | FastAPI REST API — ingestion endpoints, search, notes, health checks. Primary backend entry point. |
| `apps/web/` | Next.js analyst dashboard — document upload, search UI, notes editor. No pages implemented in v0.1 skeleton. |

### `services/`

Python worker services. Each is an independent deployable unit invoked by Celery tasks or run as a standalone process.

| Path | Responsibility |
|------|----------------|
| `services/collectors/` | Public-source collection jobs (RSS, APIs, sitemaps). **Not implemented in v0.1.** |
| `services/processors/` | Document normalization, OCR, language detection, entity extraction. **Future.** |
| `services/search/` | OpenSearch and Qdrant indexing workers. **Future.** |
| `services/graph/` | Neo4j relationship sync workers. **Future.** |
| `services/timeline/` | Event ordering and timeline construction. **Future.** |
| `services/maps/` | Geographic resolution and map tile generation. **Future.** |
| `services/briefings/` | AI-assisted briefing draft generation. **Future.** |
| `services/opencti_connector/` | OpenCTI STIX export/import bridge. **Future.** |

### `packages/`

Shared libraries consumed by apps and services.

| Path | Responsibility |
|------|----------------|
| `packages/shared-types/` | TypeScript and Python type definitions shared across frontend and backend. |
| `packages/ui/` | Reusable React UI components (Tailwind). |
| `packages/config/` | Shared configuration schemas, environment validation. |

### `database/`

| Path | Responsibility |
|------|----------------|
| `database/migrations/` | Alembic (PostgreSQL) migration scripts. |
| `database/postgres/` | Initial schema SQL, seed data, PostgreSQL-specific configs. |
| `database/neo4j/` | Cypher schema, constraints, indexes. |
| `database/opensearch/` | Index mappings and settings templates. |

### `data/`

Local evidence storage. **Never committed to git.** See `.gitignore`.

| Path | Responsibility |
|------|----------------|
| `data/archive/raw/` | Original collected files (PDF, HTML, images, etc.) |
| `data/archive/processed/` | Normalized text and cleaned documents |
| `data/archive/ocr/` | OCR output from scanned documents |
| `data/archive/metadata/` | Sidecar JSON metadata per archived file |
| `data/imports/` | Staging area for bulk manual imports |
| `data/exports/` | Generated exports (reports, STIX, CSV) |
| `data/backups/` | Local database and archive backups |

### `scripts/`

Development and operations scripts: database setup, reindexing, backup, health checks.

### `tests/`

Integration and end-to-end tests. Unit tests live alongside the code they test.

### `docs/`

Supplementary documentation beyond root-level markdown files.

---

## Infrastructure Services (Docker Compose)

| Service | Port | Purpose |
|---------|------|---------|
| PostgreSQL | 5432 | Primary relational database |
| Neo4j | 7474, 7687 | Relationship graph (future) |
| OpenSearch | 9200 | Full-text search |
| Qdrant | 6333 | Vector embeddings (future) |
| Redis | 6379 | Celery broker and cache |

Application services (`api`, `web`, workers) run locally during development and are added to Compose in later milestones.

---

## Processing Pipeline (Future)

Every document follows this workflow once processors are implemented:

```
Normalize → Language Detection → Translation → OCR
    → Entity Extraction → Event Extraction → Relationship Extraction
    → Geographic Resolution → Deduplication → Embeddings
    → Database Storage → Search Index → Graph Update → Timeline Update
```

Version 0.1 stops after: **Normalize → Database Storage → Search Index** (manual trigger only).

---

## Upload-To-Search Flow

Stage 3.5 and Stage 4 extend manual ingestion:

```
Manual Upload
  → Validate file
  → Preserve original in data/archive/raw/YYYY/MM/DD/
  → Extract basic text
  → Suggest descriptive metadata and tags
  → Store PostgreSQL records and archive manifest
  → Build normalized search document
  → Index into OpenSearch when enabled
```

PostgreSQL remains the source of truth. OpenSearch is only a rebuildable search index. If OpenSearch is disabled or unavailable, upload still succeeds and `GET /search` uses PostgreSQL fallback search across document metadata, tags, text, source names, and analyst notes.

Reindexing flow:

```
PostgreSQL documents + sources + tags + text + notes
  → search_document_builder
  → trace_documents OpenSearch index
```

The reindex script is `scripts/reindex_opensearch.py`.

---

## API Design Principles

- RESTful endpoints with OpenAPI documentation (auto-generated by FastAPI)
- All responses include provenance metadata where applicable
- Idempotent ingestion — duplicate file hashes are rejected, not overwritten
- Pagination on all list endpoints
- Analyst notes are versioned and attributed

---

## Frontend Design Principles

- Server components where possible (Next.js App Router)
- Tailwind CSS for styling; shared components in `packages/ui`
- All analytical displays link back to source evidence
- No unsupported claims rendered without analyst confirmation

---

## Security Model (Future)

Version 0.1 assumes a single local analyst. Future versions add:

- Local authentication (no cloud dependency)
- Role-based access for multi-analyst teams
- Audit logging on all write operations
- Encrypted backups
