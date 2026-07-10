-- TRACE — Neo4j schema
-- Applied manually or via init script in future milestones

-- Constraints (Version 0.3+)
-- CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE;

-- Indexes (Version 0.3+)
-- CREATE INDEX entity_type IF NOT EXISTS FOR (e:Entity) ON (e.entity_type);
-- CREATE INDEX entity_name IF NOT EXISTS FOR (e:Entity) ON (e.canonical_name);
