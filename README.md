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

# Backend (when implemented)
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend (when implemented)
cd apps/web
npm install
npm run dev
```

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
