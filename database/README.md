# Database

Database schemas, migrations, and initialization scripts.

## Structure

| Path | Purpose |
|------|---------|
| `migrations/` | Alembic migration scripts for PostgreSQL |
| `postgres/` | Initial schema SQL, seed data, init scripts |
| `neo4j/` | Cypher constraints, indexes, import scripts |
| `opensearch/` | Index mappings and settings templates |

## Version 0.1 Scope

- PostgreSQL schema for `sources`, `documents`, `document_text`, `analyst_notes`
- OpenSearch `documents` index mapping
- Neo4j and Qdrant schemas are placeholders for future milestones

See [DATA_MODEL.md](../DATA_MODEL.md) for the full schema design.

## Running Migrations

```bash
# From apps/api (when Alembic is configured)
alembic upgrade head
```

## Status

Skeleton only — migrations will be created during Version 0.1 implementation.
