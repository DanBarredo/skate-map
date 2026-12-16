---
trigger: model_decision
description: "Apply when writing or changing SQL, SQLAlchemy models, Alembic migrations, spatial queries, indexes, or database connection settings."
---

# Database rules (§7, §9)

## Migrations
- Never edit a migration that has already been applied. Add a new one.
- One logical change per migration. Make each migration backwards-compatible with the previous app release (expand, then contract in a later release).
- The first migration enables the `postgis`, `pg_trgm` and `citext` extensions.
- Run migrations over Neon's direct connection, not the pooler. The API uses the pooled connection string. Check Neon's pooling documentation for prepared-statement limits with SQLAlchemy and asyncpg before changing connection code.
- Always test migrations from scratch and from the previous head.

## Spatial queries
- Store locations as `geography(Point, 4326)`. Build points with `ST_MakePoint(lng, lat)`: longitude first.
- Radius search uses `ST_DWithin` with metres. Viewport search uses `ST_MakeEnvelope` with the `&&` operator and a maximum bounding-box size.
- Keep a GiST index on `spots.location`. At 1,000 rows the planner prefers a sequential scan, so verify index use with `EXPLAIN ANALYZE` after `SET enable_seqscan = off`.
- Duplicate detection combines `ST_DWithin` (30 m) with `pg_trgm` name similarity, and ignores other users' private spots.

## Query hygiene
- Spot reads go through repository functions that apply visibility, status and soft-delete filters in one place.
- Keyset pagination only. No OFFSET.
- Enforce rules with constraints (unique partial index for one open report per user per spot; composite primary key for favourites), not only application code.
- Soft delete spots; hard delete personal data on account deletion.

## Neon free plan limits
- Roughly 1 GB storage and 100 compute-hours per project per month, and compute suspends after 5 minutes idle. Seed 1,000 spots only and keep load tests short.
