-- TRACE — PostgreSQL initialization
-- Runs automatically on first Docker Compose startup via docker-entrypoint-initdb.d
-- Full schema will be managed by Alembic migrations in Version 0.1

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Placeholder: Alembic migrations will create tables
-- See DATA_MODEL.md for schema design
