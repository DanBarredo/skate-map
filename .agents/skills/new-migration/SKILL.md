---
name: new-migration
description: "Creates a safe Alembic migration for a schema change, including PostGIS indexes and extensions, with tests from scratch and from the previous head. Use when a model, column, index or constraint changes."
---

# Create a database migration

1. **Spec first.** Confirm the change is described in §7 (data model). If not, propose the spec update before writing the migration.
2. **Never edit applied migrations.** Check history; always add a new revision.
3. **Generate and review.** Run `alembic revision --autogenerate`, then read and correct the result by hand. Autogenerate misses PostGIS indexes, extensions, partial indexes and enum changes.
4. **Keep it backwards-compatible.** The previous app release must keep working against the new schema (expand now, contract in a later release). One logical change per migration.
5. **Spatial and search details.** `geography(Point, 4326)` columns get a GiST index. The first migration runs `CREATE EXTENSION IF NOT EXISTS` for `postgis`, `pg_trgm` and `citext`. Use partial indexes where §7 specifies them.
6. **Test it.** Apply from an empty database and upgrade from the previous head, against a real PostGIS container. Add or update tests for any new constraint.
7. **Neon.** Migrations run over the direct connection, not the pooler. Keep the data volume in mind: the free plan allows roughly 1 GB.
8. **Report.** Show the generated SQL (`alembic upgrade --sql`) and flag the migration for human review. Do not run it against any deployed database.
