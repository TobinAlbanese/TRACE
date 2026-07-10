# Data Model — Version 0.1 (Step 1)

PostgreSQL schema for TRACE. Neo4j, OpenSearch, and Qdrant schemas remain in `database/neo4j/` and `database/opensearch/` as placeholders for later milestones.

**Status:** Implemented in Step 1. SQLAlchemy models live in `apps/api/app/models/`. Alembic migration: `database/migrations/versions/001_initial_step1_schema.py`.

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

## Intentionally Not Included (Step 1)

| Feature | Planned Milestone |
|---------|-------------------|
| `entities` table | Version 0.2 |
| `entity_mentions` table | Version 0.2 |
| `events` table | Version 0.3 |
| `relationships` table | Version 0.3 |
| `locations` table | Version 0.6 |
| Entity-linked analyst notes | Version 0.2 |
| OpenSearch index population | Version 0.1 Step 3 |
| Qdrant embeddings | Version 0.4 |
| Neo4j graph sync | Version 0.3 |
| Authentication / analyst attribution | Version 1.0 |
| Soft-delete columns | Future |

---

## OpenSearch Index (Planned — Step 3)

Index name: `documents` — mapping defined in `database/opensearch/documents-index.json`. Not populated in Step 1.

---

## Migration Commands

```bash
# From repository root
alembic -c database/alembic.ini upgrade head    # apply
alembic -c database/alembic.ini downgrade -1    # reverse last
```
