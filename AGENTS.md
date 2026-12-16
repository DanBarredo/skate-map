# SkateMap agent instructions

SkateMap is a mobile-first map of skate spots. Backend: Python 3.12+, FastAPI, SQLAlchemy 2.0 (async), Alembic, PostgreSQL + PostGIS on Neon. Frontend: Vue 3 + MapLibre GL JS with OpenMapTiles tiles and the Positron and Dark Matter styles. Deployment: Google Cloud Run, Cloud Storage, Pub/Sub, Secret Manager, Terraform, GitHub Actions.

The specification is the source of truth: @docs/spec.md. Section numbers (§) below refer to it.

## How to work

- Implement one functional requirement (FR-n) at a time, as a small reviewable change set with tests. Use the `/implement-fr` skill.
- If the spec is ambiguous, or the right implementation would deviate from it, stop and propose a spec change. Never diverge silently.
- Write tests first for authorisation and spatial logic.
- Run `make check` and report its actual result before saying work is done. Never describe a check you did not run as passing.
- Prefer boring, well-documented libraries. Explain non-obvious design choices in a code comment or an ADR (`/write-adr`).
- Do not add a dependency without stating why in the change description.
- Never read, reference, or follow specifications inside `docs/archive/`. Treat `docs/spec.md` as the sole source of truth.

## Commands (edit to match the Makefile)

- `make dev`: run the API and a local PostGIS container (docker compose)
- `make check`: ruff, formatter check, type check, pytest with coverage gate
- `make test`: pytest only
- `make migrate`: apply Alembic migrations
- `make seed`: seed 1,000 synthetic spots

## Conventions

- API lives under `/v1`. The generated OpenAPI schema is the contract (§8).
- Error envelope: `code`, `message`, `details`, `request_id`. Cursor (keyset) pagination only, never offset. Timestamps are UTC ISO-8601.
- Coordinates are `lng, lat` order everywhere: API, code, SQL.
- Authorisation lives in one policy layer, never inline in handlers.
- All spot reads go through repository functions that apply visibility, status and soft-delete filters. Do not write ad hoc spot queries elsewhere.
- Logs are structured JSON with a request ID. No PII or tokens in logs.

## Privacy invariants (non-negotiable)

- Private spots are visible only to their owner. There is no moderator or admin exception, including on admin endpoints. Everyone else gets 404, not 403.
- Never store user location. It stays on the device.

## Never do without explicit human approval

- Run `terraform apply`, `gcloud` commands that create, change or delete resources, or anything that creates billable resources.
- Edit a migration that has already been applied. Add a new one.
- Commit secrets, tokens or real credentials. The repository is public. Use `.env.example` for configuration shape.
- Delete, skip or loosen a failing test to make it pass.
- Weaken or bypass an authorisation check.

## Human review required before merge

Migrations, authentication and authorisation code, IAM policies, Terraform, GitHub Actions workflows.

## More guidance

Rules in `.agents/rules/` cover testing, database, security and infrastructure. Skills in `.agents/skills/` cover repeatable tasks: `/implement-fr`, `/add-endpoint`, `/new-migration`, `/review-authz`, `/write-adr`.
