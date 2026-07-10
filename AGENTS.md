# AI Agent Rules

Instructions for AI coding agents (Cursor, Claude, Copilot, etc.) working on this repository.

---

## Project Context

This is a **local-first public-source intelligence research platform**. It organizes, archives, and analyzes publicly available information for academic research and evidence-backed analysis.

Read these documents before making changes:

- [PROJECT_BRIEF.md](./PROJECT_BRIEF.md) — what the platform is and is not
- [ARCHITECTURE.md](./ARCHITECTURE.md) — system design and folder layout
- [SOURCE_POLICY.md](./SOURCE_POLICY.md) — data collection and provenance rules
- [DATA_MODEL.md](./DATA_MODEL.md) — database schema
- [ROADMAP.md](./ROADMAP.md) — current milestone and future stages

---

## Current Milestone: Version 0.1

Build only what Version 0.1 requires:

- Manual document ingestion
- Evidence archive with provenance
- Metadata storage in PostgreSQL
- Basic document search via OpenSearch
- Analyst notes

**Do not implement** until a later milestone:

- Automated collectors or scrapers
- Entity extraction pipelines
- Neo4j graph population
- Timeline engine
- Map visualization
- AI briefing generation
- Authentication systems

---

## Mandatory Rules

### 1. Follow the Architecture
- Place code in the correct folder per [ARCHITECTURE.md](./ARCHITECTURE.md)
- Do not create parallel structures or duplicate functionality
- Use existing abstractions before creating new ones

### 2. Preserve Evidence Chains
- Every database write for documents must include provenance fields
- Never delete archived files — soft-delete in the database only
- AI-generated content must cite source document IDs

### 3. No Unsupported Claims
- Do not build features that generate intelligence judgments
- AI outputs are drafts; analysts decide
- Label confidence levels on all analytical content

### 4. Respect Source Policy
- Do not implement scraping of login-protected, paywalled, or restricted sources
- Collectors must check robots.txt and rate limits
- Never add code to bypass CAPTCHAs or access controls

### 5. Minimize Scope
- Make the smallest correct change for the task
- Do not refactor unrelated code
- Do not add features beyond the current milestone unless explicitly asked

### 6. Add Tests
- Write tests for new API endpoints and service logic
- Place integration tests in `tests/`
- Unit tests live alongside the code they test

### 7. Document Changes
- Update relevant docs when changing architecture or data model
- Add docstrings to public functions and API endpoints
- Update ROADMAP.md milestone status when completing features

### 8. Ask Before Redesigning
- Do not redesign major systems (database schema, API structure, folder layout) without explicit approval
- Propose changes in a comment or discussion before implementing

---

## Code Conventions

### Python (backend, services)
- Python 3.12+
- FastAPI for API endpoints
- SQLAlchemy 2.x for ORM
- Pydantic v2 for schemas
- Type hints on all functions
- Format with `ruff format`; lint with `ruff check`

### TypeScript (frontend, packages)
- Next.js App Router
- Strict TypeScript
- Tailwind CSS for styling
- Shared types in `packages/shared-types`
- Reusable components in `packages/ui`

### Database
- Alembic for PostgreSQL migrations in `database/migrations/`
- UUID primary keys
- Timestamps on all tables

### Git
- Conventional commit messages: `feat:`, `fix:`, `docs:`, `chore:`, `test:`
- One logical change per commit
- Do not commit secrets, `.env`, or `data/` contents

---

## What Agents Should Not Do

- Implement web scraping without explicit approval and SOURCE_POLICY compliance review
- Add cloud-only dependencies (platform is local-first)
- Remove or overwrite archived evidence files
- Generate fake or synthetic intelligence data for testing (use fixtures based on public domain content)
- Add authentication before Version 1.0 unless explicitly requested
- Create markdown documentation files unless asked

---

## Getting Started Checklist

When beginning work on this repository:

1. Read PROJECT_BRIEF.md and SOURCE_POLICY.md
2. Check ROADMAP.md for the current milestone
3. Review ARCHITECTURE.md for where your code belongs
4. Check DATA_MODEL.md before writing database code
5. Run `docker compose up -d` to start infrastructure
6. Confirm which milestone feature you are implementing
7. Write tests alongside implementation
