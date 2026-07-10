# Roadmap

Development proceeds in staged milestones. Each stage builds on the previous one. Do not skip ahead without completing foundational work.

---

## Version 0.1 — Manual Ingestion & Evidence Archive (Current)

**Goal:** Establish the core evidence workflow without automation.

| Feature | Status |
|---------|--------|
| Monorepo structure and documentation | Complete |
| Docker Compose infrastructure | Complete |
| Step 1: PostgreSQL data model (SQLAlchemy + Alembic + Pydantic) | Complete |
| Step 2: Manual document upload (PDF, HTML, text) | Complete |
| Evidence archive with file hashing | Complete |
| Metadata storage (source URL, dates, provenance) | Complete |
| **Stage 3: Evidence archive hardening** | **Complete** |
| Stage 3.5: Automatic metadata and tag suggestions | Complete |
| Stage 4: Backend API + OpenSearch search/indexing | Complete |
| Stage 4.5: Backend API / retrieval refinement | Planned |
| Stage 5: Frontend dashboard shell | Planned |
| Stage 6: Basic database search | Planned |
| Analyst notes linked to documents | Complete |

**Out of scope for 0.1:**
- Automated collectors
- Entity extraction
- Graph database population
- Timeline engine
- AI briefings
- Maps

---

## Version 0.2 — Entity Extraction & Profiles

- Named entity extraction pipeline (people, orgs, locations, events)
- Entity deduplication and resolution
- Basic entity profiles with evidence links
- Entity mention indexing in OpenSearch
- Processing logs and pipeline status

---

## Version 0.3 — Timelines & Relationships

- Event extraction and chronological ordering
- Timeline views per entity and per topic
- Neo4j relationship graph (evidence-backed edges)
- Relationship confidence scoring
- First-seen / last-seen tracking

---

## Version 0.4 — Search & Discovery

- Semantic search via Qdrant embeddings
- Universal search across entities and documents
- Faceted filtering (date, source, entity type, region)
- Saved searches and research projects

---

## Version 0.5 — Automated Public-Source Collection

- Approved source collectors (RSS, public APIs, sitemaps)
- Rate limiting and robots.txt compliance
- Scheduled collection jobs (Celery + APScheduler)
- Deduplication against existing archive
- Collection audit logs

**Policy reminder:** Collectors must comply with [SOURCE_POLICY.md](./SOURCE_POLICY.md). No login-protected, paywalled, or restricted sources.

---

## Version 0.6 — Maps & Geographic Analysis

- Location entity resolution
- Interactive map views (QGIS integration or web maps)
- Geographic activity timelines
- Region-based filtering

---

## Version 0.7 — AI Briefing Assistant

- Local LLM integration (Ollama)
- Daily briefing drafts from new evidence
- Entity summary drafts with source citations
- Analyst review and edit workflow
- No unsupported claims — all AI output cites evidence

---

## Version 0.8 — Exports & Integrations

- OpenCTI connector
- MISP taxonomy support
- Zotero / Obsidian export
- Maltego export
- Structured report generation

---

## Version 1.0 — Hardening & Production

- Authentication and multi-analyst support
- Backup and disaster recovery
- Performance optimization
- Comprehensive test coverage
- Security audit
- Deployment documentation

---

## Development Stages Summary

```
Stage 0:  Project skeleton & infrastructure     ✓ Complete
Stage 1:  Core data model (PostgreSQL)          ✓ Complete
Stage 2:  Manual ingestion & archive            ✓ Complete
Stage 3:  Evidence archive hardening            ✓ Complete
Stage 3.5: Metadata and tag suggestions          ✓ Complete
Stage 4:  Backend API + OpenSearch search        ✓ Complete
Stage 4.5: Backend retrieval refinement          Next
Stage 5:  Frontend dashboard
Stage 6:  Saved searches and richer filters
Stage 7:  Frontend search experience
Stage 8:  Entity extraction & profiles
Stage 9:  Timelines & relationship graph
Stage 10: Maps, collectors, AI, exports, hardening
```

Each stage should produce a working, testable increment. Prefer small PRs over large rewrites.
