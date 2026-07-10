# Claude Agent Context

This file provides context for Claude and other AI agents working in this repository.

---

## Project

**TRACE** — a local-first public-source intelligence research platform for academic research, OSINT organization, source archiving, entity extraction, timelines, relationship graphs, search, and AI-assisted briefing drafts.

---

## Current State

**Version 0.1 in progress** — Stage 1 core PostgreSQL data model, Stage 2 manual document ingestion, Stage 3 evidence archive hardening, Stage 3.5 metadata/tag suggestions, and Stage 4 backend search/indexing are implemented. Frontend upload, automated collectors, entity extraction, graph, timeline, and AI briefing features are not implemented yet.

### Version 0.1 Goal

Manual document ingestion, evidence archive, metadata storage, basic document search, and analyst notes.

---

## Key Documents

| File | Read when... |
|------|-------------|
| [PROJECT_BRIEF.md](./PROJECT_BRIEF.md) | Understanding project purpose and philosophy |
| [ARCHITECTURE.md](./ARCHITECTURE.md) | Deciding where code belongs |
| [SOURCE_POLICY.md](./SOURCE_POLICY.md) | Working on collectors, ingestion, or AI features |
| [DATA_MODEL.md](./DATA_MODEL.md) | Writing database models or migrations |
| [ROADMAP.md](./ROADMAP.md) | Checking what's in scope for the current milestone |
| [AGENTS.md](./AGENTS.md) | Full agent rules and conventions |

---

## Hard Constraints

1. **Public sources only** — no hacked, leaked, private, paywalled, or login-protected data
2. **Evidence-backed** — every record links to source provenance
3. **Analyst-centric** — AI assists; humans judge
4. **Local-first** — no mandatory cloud dependencies
5. **Staged development** — build only the current milestone

---

## Repository Layout

```
apps/api/          → FastAPI backend
apps/web/          → Next.js frontend
services/          → Python workers (collectors, processors, search, graph, etc.)
packages/          → shared-types, ui, config
database/          → migrations, postgres, neo4j, opensearch schemas
data/              → local archive (gitignored)
scripts/           → dev/ops scripts
tests/             → integration tests
docs/              → supplementary docs
```

---

## Tech Stack

- **Backend:** FastAPI, SQLAlchemy, Celery, Python 3.12+
- **Frontend:** Next.js, TypeScript, Tailwind CSS
- **Databases:** PostgreSQL, Neo4j, OpenSearch, Qdrant, Redis
- **Infrastructure:** Docker Compose

---

## When Implementing Features

1. Check ROADMAP.md — is this feature in the current milestone?
2. Check ARCHITECTURE.md — which folder does this belong in?
3. Check DATA_MODEL.md — what tables and fields are needed?
4. Check SOURCE_POLICY.md — does this comply with collection rules?
5. Write tests
6. Update docs if architecture or data model changes

---

## Do Not

- Build automated collectors in Version 0.1
- Implement entity extraction before Version 0.2
- Add Neo4j graph features before Version 0.3
- Generate unsupported intelligence claims
- Bypass access controls or scrape restricted sources
- Commit `.env`, secrets, or `data/` contents
