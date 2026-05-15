---
name: phoenix-database-design
description: Database decisions (engine, ORM, schema, indexing). Invoked by the Architect (Alan) during Solutioning. Teaches how to THINK, not copy SQL.
agent_owner: architect
phase: 3-solutioning
source:
  origin: awesome-skills
  upstream_name: database-design
  upstream_date: 2026-02-27
---

# Phoenix Database Design

Deliberate persistence decisions. Avoids the "PostgreSQL for everything" reflex and forces evaluating context (size, write vs read, deployment, cost).

## Prerequisites
- Estimated data volume and operation rates (from PRD)
- Initial domain model (entities + relationships)

## When to use
- Start of a new project (engine + ORM choice)
- Adding a new bounded context with distinct persistence
- Refactor of existing data model
- Optimisation of slow production queries (with EXPLAIN)

## When NOT to use
- Just adding a column to an existing table → go to [[phoenix-dev-story]]
- Simple migration only → use DevOps workflow

## Core principle
**ASK before assuming.** Ask the user about database preference when unclear. Do not default to PostgreSQL.

## Workflow

### 1. Engine choice
| Scenario | Recommendation |
|---|---|
| Small app, single-region, serverless deploy | **SQLite** (Turso/D1) |
| Global edge, low-latency reads | **Turso** / **Neon** |
| OLTP relational workload, complex joins | **PostgreSQL** (Neon, RDS, Supabase) |
| Time-series, metrics | **TimescaleDB** / **InfluxDB** |
| Schema-less documents / search | **MongoDB** / **OpenSearch** |
| Cache, sessions, pub/sub | **Redis** / **Valkey** |
| OLAP analytics | **DuckDB** / **ClickHouse** / **BigQuery** |

### 2. ORM/query builder choice
| Need | Recommendation |
|---|---|
| TypeScript-first, schema-as-code, lightweight | **Drizzle** |
| Automatic migrations, larger ecosystem | **Prisma** |
| SQL-first with types | **Kysely** |
| Python | **SQLAlchemy 2.x** (Core+ORM) |
| Raw SQL with types | `pgtyped`, `sqlc` |

### 3. Schema design
- **Normalise up to 3NF**, denormalise only with measured justification
- **Surrogate PKs** (`UUIDv7` or `bigserial`) in most cases; natural keys only if immutable
- **Soft delete** only with a real audit requirement (otherwise full delete + audit log)
- **Timestamps** always: `created_at`, `updated_at`, in UTC, ISO 8601
- **Constraints** in the DB, not just the app (FKs, CHECK, UNIQUE, NOT NULL)

### 4. Indexing
- Always index FKs
- Composite indexes ordered to match WHERE predicates (leftmost match)
- Partial indexes for queries with a fixed filter (`WHERE active = true`)
- Don't index everything: each index costs writes and storage
- Verify usage via `pg_stat_user_indexes` / equivalent

### 5. Validation
- Run `EXPLAIN ANALYZE` on the top 5 most frequent queries
- Test with realistic volume (10× expected production)
- Identify N+1 before release

## Output
- `{planning_artifacts}/data-model.md` — entities, relationships, decisions
- `{planning_artifacts}/migrations/` — initial DDL
- `{planning_artifacts}/data-decisions.md` — engine/ORM choice with trade-offs

## Handoff
- → Architect (Alan): include ER diagram in `architecture.md`
- → [[phoenix-api-design]]: schema shapes resource/type design
- → [[phoenix-create-epics-and-stories]]: migrations as technical tasks

## Anti-patterns
- Default to PostgreSQL for a simple app (SQLite suffices)
- `SELECT *` in production
- JSON blob when the schema is known
- Ignoring N+1
- No index on FK columns
- Destructive migrations without backup/rollback plan
