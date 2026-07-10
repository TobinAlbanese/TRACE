# Data Model — Version 0.1

PostgreSQL schema for TRACE. Neo4j, OpenSearch, and Qdrant schemas remain in `database/neo4j/` and `database/opensearch/` as placeholders for later milestones.

**Status:** Step 1 schema is implemented. Stage 2 manual ingestion and Stage 3 archive hardening use the schema to preserve uploaded originals, metadata, extracted text, tags, manifests, source reliability metadata, and processing logs. SQLAlchemy models live in `apps/api/app/models/`. Alembic migration: `database/migrations/versions/001_initial_step1_schema.py`.

---

## Design Principles

1. Every document links to a source and preserves provenance metadata
2. Analyst notes are separate from document facts and future AI-generated content
3. UUID primary keys on all entity tables
4. `created_at` / `updated_at` timestamps on all tables except join/audit tables where noted
5. Soft-delete of archive files is a future concern; records use foreign key cascades carefully

---

## Entity Relationship Diagram

```
sources ──< documents ──< document_texts
              │
              ├──< analyst_notes
              ├──< processing_logs
              └──<> document_tags <>── tags
              
documents ──< documents  (duplicate_of_document_id, self-referential)
```

---

## Step 1 Tables

### `sources`

**Purpose:** Stores information about where a document came from — websites, publications, datasets, or manual uploads.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | UUID | NO | Primary key |
| `name` | VARCHAR(255) | NO | Human-readable source name |
| `source_type` | ENUM | NO | website, publication, dataset, manual, api, rss |
| `homepage_url` | VARCHAR(2048) | YES | Source homepage or root URL |
| `description` | TEXT | YES | Description of the source |
| `country` | VARCHAR(100) | YES | Source country |
| `region` | VARCHAR(100) | YES | Source region |
| `language` | VARCHAR(10) | YES | Primary language (ISO 639-1) |
| `reliability_score` | SMALLINT | YES | Analyst-assigned reliability (1–5) |
| `notes` | TEXT | YES | Analyst notes about the source |
| `created_at` | TIMESTAMPTZ | NO | Record creation time |
| `updated_at` | TIMESTAMPTZ | NO | Last update time |

**Relationships:** One source has many documents.

**Indexes:** `ix_sources_name`, `ix_sources_source_type`

---

### `documents`

**Purpose:** Main metadata record for an archived public-source document. Central provenance anchor for Version 0.1.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | UUID | NO | Primary key |
| `source_id` | UUID FK → sources | NO | Originating source |
| `title` | VARCHAR(500) | NO | Document title |
| `author` | VARCHAR(500) | YES | Author if known |
| `publisher` | VARCHAR(500) | YES | Publisher if known |
| `url` | VARCHAR(2048) | YES | Original public URL |
| `document_type` | ENUM | NO | report, article, pdf, html, etc. |
| `publication_date` | DATE | YES | Original publication date |
| `collection_date` | TIMESTAMPTZ | NO | When archived in the platform |
| `language` | VARCHAR(10) | YES | Document language |
| `country` | VARCHAR(100) | YES | Document country context |
| `region` | VARCHAR(100) | YES | Document region context |
| `archive_path` | VARCHAR(1024) | YES | Path in `data/archive/raw/` |
| `original_filename` | VARCHAR(500) | YES | Original uploaded filename |
| `content_hash_sha256` | VARCHAR(64) | NO | SHA-256 of raw file (dedup key) |
| `file_size_bytes` | BIGINT | YES | Original file size |
| `mime_type` | VARCHAR(255) | YES | MIME type |
| `processing_status` | ENUM | NO | pending, processing, indexed, failed |
| `extraction_method` | ENUM | NO | manual_upload, collector, import, etc. |
| `is_duplicate` | BOOLEAN | NO | Whether this is a duplicate record |
| `duplicate_of_document_id` | UUID FK → documents | YES | Canonical document if duplicate |
| `created_at` | TIMESTAMPTZ | NO | Record creation time |
| `updated_at` | TIMESTAMPTZ | NO | Last update time |

**Relationships:**
- Belongs to one `source`
- Has one optional `document_text`
- Has many `analyst_notes`, `processing_logs`, `document_tags`
- Self-referential duplicate tracking via `duplicate_of_document_id`

**Indexes:**
- `ix_documents_source_id`
- `ix_documents_content_hash_sha256`
- `ix_documents_processing_status`
- `ix_documents_collection_date`
- `ix_documents_publication_date`
- `uq_documents_content_hash_canonical` — unique partial index where `is_duplicate IS FALSE`

---

### `document_texts`

**Purpose:** Extracted or OCR'd text from an archived document. Used for full-text search indexing in Step 3.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | UUID | NO | Primary key |
| `document_id` | UUID FK → documents | NO | Parent document (one-to-one) |
| `full_text` | TEXT | YES | Raw extracted text |
| `cleaned_text` | TEXT | YES | Normalized text for search |
| `text_length` | INTEGER | YES | Character or word count |
| `language_detected` | VARCHAR(10) | YES | Detected language |
| `extraction_method` | ENUM | YES | How text was extracted |
| `created_at` | TIMESTAMPTZ | NO | Record creation time |
| `updated_at` | TIMESTAMPTZ | NO | Last update time |

**Constraints:** One text record per document (`uq_document_texts_document_id`)

**Indexes:** `ix_document_texts_document_id`

---

### `analyst_notes`

**Purpose:** Human analyst notes connected to documents. Kept separate from document facts and future AI summaries.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | UUID | NO | Primary key |
| `document_id` | UUID FK → documents | NO | Linked document |
| `title` | VARCHAR(500) | YES | Note title |
| `body` | TEXT | NO | Note content (Markdown) |
| `note_type` | ENUM | NO | observation, assessment, gap, hypothesis |
| `confidence` | ENUM | YES | confirmed, probable, possible, speculative |
| `created_at` | TIMESTAMPTZ | NO | Record creation time |
| `updated_at` | TIMESTAMPTZ | NO | Last update time |

**Indexes:** `ix_analyst_notes_document_id`

---

### `tags`

**Purpose:** Reusable tags for organizing documents by topic, project, or region.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | UUID | NO | Primary key |
| `name` | VARCHAR(100) | NO | Tag label (unique) |
| `description` | TEXT | YES | Tag description |
| `created_at` | TIMESTAMPTZ | NO | Record creation time |
| `updated_at` | TIMESTAMPTZ | NO | Last update time |

**Constraints:** Unique tag name (`uq_tags_name`)

**Indexes:** `ix_tags_name`

---

### `document_tags`

**Purpose:** Many-to-many join between documents and tags.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `document_id` | UUID FK → documents | NO | Primary key (composite) |
| `tag_id` | UUID FK → tags | NO | Primary key (composite) |
| `created_at` | TIMESTAMPTZ | NO | When tag was applied |

**Indexes:** `ix_document_tags_document_id`, `ix_document_tags_tag_id`

---

### `processing_logs`

**Purpose:** Audit trail for document processing steps and errors.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | UUID | NO | Primary key |
| `document_id` | UUID FK → documents | NO | Processed document |
| `step_name` | VARCHAR(100) | NO | Step identifier (normalize, ocr, index, etc.) |
| `status` | ENUM | NO | started, completed, failed |
| `message` | TEXT | YES | Summary message |
| `error_details` | TEXT | YES | Error details if failed |
| `started_at` | TIMESTAMPTZ | YES | Step start time |
| `completed_at` | TIMESTAMPTZ | YES | Step completion time |
| `created_at` | TIMESTAMPTZ | NO | Log record creation time |

**Indexes:** `ix_processing_logs_document_id`, `ix_processing_logs_step_name`, `ix_processing_logs_status`

---

## PostgreSQL ENUM Types

| Enum | Values |
|------|--------|
| `source_type` | website, publication, dataset, manual, api, rss |
| `document_type` | report, article, book, web_page, court_record, government_publication, dataset, pdf, html, text, image, audio, video, other |
| `processing_status` | pending, processing, indexed, failed |
| `extraction_method` | manual_upload, collector, import, ocr, pdf_extract, html_extract, text_extract |
| `note_type` | observation, assessment, gap, hypothesis |
| `confidence_level` | confirmed, probable, possible, speculative |
| `processing_log_status` | started, completed, failed |

---

## Stage 2-3 Manual Ingestion And Archive Behavior

Stage 2 and Stage 3 use the existing Step 1 tables without adding new tables.

### Source

Manual uploads must still have a source chain. If `source_id` is provided, the uploaded document is attached to that source. If no `source_id` is provided, ingestion reuses or creates a `sources` row from `source_name`; when no source name is supplied, it uses `Manual Upload`.

`reliability_score` is an optional analyst-controlled 1-5 field on `sources`. It records an analyst's source reliability assessment for later filtering and review. It is not an objective truth generated by TRACE.

### Document

Each new upload creates one canonical `documents` row with:

- `source_id`
- `title`
- `url` from the optional `document_url` form field
- `publication_date`, language, country, and region metadata when supplied
- `collection_date` set at ingestion time in UTC
- `archive_path` pointing to the preserved original file
- `original_filename`, `mime_type`, and `file_size_bytes`
- `content_hash_sha256` generated from the original upload bytes
- `extraction_method = manual_upload`
- `processing_status = processing` while archiving/extracting
- `processing_status = indexed` after successful archive preservation and basic text extraction, or `failed` when extraction fails

Stage 2 returns the existing document for duplicate uploads rather than creating another physical archive copy. The `is_duplicate` and `duplicate_of_document_id` fields remain available for future workflows that may need duplicate records, but the Stage 2 API keeps uploads idempotent.

Protected evidence fields are not editable through the Stage 3 metadata update endpoint: `content_hash_sha256`, `archive_path`, `file_size_bytes`, `original_filename`, and `collection_date`.

### DocumentText

Successful ingestion creates one `document_texts` row for the document. TXT and Markdown are decoded as text, HTML is parsed for visible text, and PDF text extraction reads embedded text only. OCR is intentionally not included.

### ProcessingLog

Ingestion writes `processing_logs` rows for:

- `upload`
- `file_validation`
- `hash`
- `duplicate_check`
- `archive`
- `text_extraction`
- `document_completed`
- `archive_manifest`

Duplicate uploads write processing logs against the existing canonical document and skip archive and text writes.

### Tags

Manual tags use the existing `tags` and `document_tags` tables. Upload and metadata update endpoints accept manually supplied tags, normalize them to lowercase trimmed names, reuse existing tag rows, and attach them through `document_tags`. TRACE does not perform AI tagging in Stage 3.

### Archive Paths And Hashes

Original files are stored by collection date, not by topic, country, tag, or analyst project:

```text
data/archive/raw/YYYY/MM/DD/<document_id>_<sha256_short>_<safe_original_filename>
```

The database stores meaning and metadata. The archive stores immutable original evidence. `content_hash_sha256` is the deduplication key and allows the preserved file to be verified later.

### Archive Manifests

Stage 3 writes a local JSON manifest for each document:

```text
data/archive/metadata/YYYY/MM/DD/<document_id>.json
```

The manifest includes the document ID, title, source ID/name, original filename, archive path, SHA-256 hash, file size, MIME type, document type, publication and collection dates, language, country, region, URL, processing status, extraction method, and timestamps.

PostgreSQL remains the application source of truth. The manifest is a local backup/readability aid for the evidence archive.

### Archive Verification

The archive status endpoint recalculates file size and SHA-256 from the archived original and compares them with `documents.file_size_bytes` and `documents.content_hash_sha256`. It reports missing files and hash mismatches without exposing arbitrary local file access.

---

## Intentionally Not Included (Step 1)

| Feature | Planned Milestone |
|---------|-------------------|
| `entities` table | Version 0.2 |
| `entity_mentions` table | Version 0.2 |
| `events` table | Version 0.3 |
| `relationships` table | Version 0.3 |
| `locations` table | Version 0.6 |
| Entity-linked analyst notes | Version 0.2 |
| OpenSearch index population | Future search stage |
| Qdrant embeddings | Version 0.4 |
| Neo4j graph sync | Version 0.3 |
| Authentication / analyst attribution | Version 1.0 |
| Soft-delete columns | Future |

---

## OpenSearch Index (Planned — Step 3)

Index name: `trace_documents` — mapping defined in `database/opensearch/documents-index.json`.

PostgreSQL remains the source of truth. OpenSearch stores a rebuildable search document:

```json
{
  "document_id": "...",
  "title": "...",
  "source_id": "...",
  "source_name": "...",
  "author": "...",
  "publisher": "...",
  "url": "...",
  "document_type": "report",
  "publication_date": "2024-01-01",
  "collection_date": "...",
  "language": "en",
  "country": "Ukraine",
  "region": "Eastern Europe",
  "tags": ["russia", "ukraine", "cyber", "energy"],
  "archive_path": "...",
  "content_hash_sha256": "...",
  "processing_status": "indexed",
  "text": "...",
  "text_length": 12345,
  "created_at": "...",
  "updated_at": "..."
}
```

The index includes `title`, `source_name`, `author`, `publisher`, `document_type`, dates, language, country, region, tags, hashes, processing status, and full extracted text. Analyst notes are included in the built search text for fallback search and future reindexing, but they remain separate PostgreSQL records.

If OpenSearch fails during upload, the document still stays preserved in PostgreSQL and `data/archive/`; a processing log records the indexing failure. `scripts/reindex_opensearch.py` rebuilds the index from PostgreSQL at any time.

---

## Stage 3.5 Metadata And Tag Suggestions

TRACE suggests metadata and tags using conservative local heuristics only:

- user-provided metadata is preserved and never overwritten
- blank titles can fall back to first heading or cleaned filename
- language detection is lightweight and local
- publication date/year is suggested only when obvious
- tags come from editable keyword maps in `apps/api/app/services/tag_rules.py`

Suggested tags are descriptive organization aids, not intelligence conclusions. Because the current schema has one `tags` table and one `document_tags` join table, automatic tags are stored as ordinary tags and returned as `generated_tags` in upload responses. They can be edited through document metadata updates.

---

## Migration Commands

```bash
# From repository root
alembic -c database/alembic.ini upgrade head    # apply
alembic -c database/alembic.ini downgrade -1    # reverse last
```
