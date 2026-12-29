# SkateMap: Product & Technical Specification

**Author:** Daniel Barredo  |  **Version:** 0.4 (draft for review)  |  **Date:** 12 December 2026  |  **Status:** Draft


## 1. Overview

SkateMap is a mobile-first web application for discovering, sharing and saving skate spots. Anyone can browse a map of spots; registered users can add spots with photos, favourite spots, report bad entries, and open a spot in their native maps app for directions.

This project doubles as a portfolio piece. The backend is the product: it should demonstrate production-grade fundamentals (authentication, spatial data, testing, CI/CD, infrastructure-as-code, observability) and a disciplined agent-assisted development workflow.

### 1.1 Goals

- Ship a deployed, publicly reachable API with a minimal mobile-first frontend.
- Demonstrate backend fundamentals: relational modelling, PostGIS spatial queries, authN/authZ, pagination, idempotency, rate limiting, background processing.
- Demonstrate engineering practice: automated tests against a real database, CI on every PR, reproducible infrastructure, structured logging and alerting.
- Demonstrate AI-fluency: spec-driven agentic development, plus one well-scoped LLM feature (§13).

### 1.2 Non-goals

- Turn-by-turn navigation (we deep-link to the user's maps app instead).
- Native mobile apps, social feeds, comments, chat, or follower graphs.
- Monetisation, ads, or analytics beyond basic operational metrics.
- Storing or tracking users' live location. User location stays on the device.

### 1.3 Success criteria

- A public URL where a stranger can register, add a spot, upload a photo, and favourite it from a phone.
- CI green on `main`, with merges deploying automatically.
- p95 latency under 200 ms for viewport queries against a seeded dataset of 1,000 spots on a warm database, with `EXPLAIN ANALYZE` output documented. **\[EDIT\]**
- A README and ADRs that let a reviewer understand the system in 10 minutes.

## 2. Users and stories

| Persona | Description |
| --- | --- |
| Explorer | Anonymous visitor browsing the map. |
| Contributor | Registered user who adds and curates spots. |
| Moderator | Trusted user or admin who reviews reports and removes content. |

**Stories**

- As an Explorer, I can see spots in the current map viewport and filter by type so I can find somewhere to skate nearby.
- As an Explorer, I can open a spot to see its description, features and photos.
- As a Contributor, I can add a spot by dropping a pin, naming it, and tagging features and type.
- As a Contributor, I can be warned if a similar spot already exists nearby, so I don't create duplicates.
- As a Contributor, I can favourite spots and see my favourites list.
- As a Contributor, I can edit or delete spots I created.
- As a Contributor, I can mark a spot private so only I can see it, and change it back to public later.
- As any user, I can report a spot that is wrong, dangerous, or inappropriate.
- As a Moderator, I can hide or remove reported public spots; I cannot see private spots.
- As a user on mobile, I can tap "Navigate" to open the spot in Apple Maps or Google Maps.

## 3. Scope and phasing

| Phase | Target | Contents |
| --- | --- | --- |
| 0: Core | Days 1–2 | Auth, spots CRUD, spatial search, favourites, reports, tests, CI, containerised deploy, minimal frontend. |
| 1: Hardening | Days 3–5 | Photo uploads (Cloud Storage signed URLs), moderation endpoints, shared-store rate limiting, observability and alerting. |
| 2: Depth | Days 6+ | Background worker, LLM features (§13), load testing, optional natural-language search with pgvector. |

The two-day estimate in Phase 0 is aggressive, especially deployment plus infrastructure-as-code. If Day 2 slips, the fallback is to deploy to Cloud Run by hand with the gcloud CLI first and codify it in Terraform in Phase 1. **\[EDIT\]**

## 4. Functional requirements

| ID | Requirement | Phase |
| --- | --- | --- |
| FR-1 | Register, log in, refresh token, log out, fetch own profile. Email verification is deferred. | 0 |
| FR-2 | Create a spot with name, description, location, type, and feature tags. | 0 |
| FR-3 | Read a single spot; update and soft-delete own spots. | 0 |
| FR-4 | List published spots within a bounding box, filterable by type and features, capped at a maximum result count. | 0 |
| FR-5 | List spots near a point within a radius, ordered by distance. | 0 |
| FR-6 | On create, detect probable duplicates (within 30 m and similar name) and return them so the client can confirm or cancel. | 0 |
| FR-7 | Favourite and unfavourite a spot (idempotent); list own favourites. | 0 |
| FR-8 | Report a spot with a reason; one open report per user per spot. | 0 |
| FR-9 | Attach photos to a spot via signed upload URLs; validate type and size. | 1 |
| FR-10 | Moderators can list reports, hide or remove public spots, and restore them; private spots are never visible to moderators. | 1 |
| FR-11 | Auto-tag photos and screen submissions asynchronously (§13). | 2 |
| FR-12 | Health, readiness and metrics endpoints. | 0 |
| FR-13 | Mark a spot as public or private. Private spots are visible only to their owner, never to moderators, including in viewport and nearby search, favourites and duplicate detection; favourites of a spot that turns private disappear for everyone but the owner. Making a spot private closes its open reports, since moderators cannot see it. | 0 |

## 5. Non-functional requirements

**Performance**

- Viewport and nearby queries use the spatial index; because the planner prefers a sequential scan at 1,000 rows, verify index usage with EXPLAIN ANALYZE with sequential scans disabled and confirm there are no sequential scans on `spots` in that mode. Latency targets apply to a warm system: Cloud Run and Neon's free plan both scale to zero (Neon after 5 minutes idle), so the first request after idle is slower and is documented separately.
- Viewport queries return at most N spots (default 200, **\[EDIT\]**); the client clusters.

**Security**

- Passwords hashed with argon2id. Access tokens short-lived (15 min); refresh tokens rotated and stored hashed.
- Authorisation enforced in a single dependency/policy layer, not scattered across handlers.
- Uploads validated by content type and magic bytes, capped at 5 MB, stored with randomised keys.
- Secrets in Google Secret Manager, injected into Cloud Run at deploy time (including the Neon connection strings, which require TLS); none in the repo, which is public: enable GitHub secret scanning and push protection, and audit the history before launch. Only `.env.example` is committed.
- Rate limits on auth endpoints and write endpoints.
- Align with the OWASP API Security Top 10; document how each relevant item is addressed.

**Privacy**

- Never store user location. Collect only email and display name. Provide account deletion (hard-delete personal data, keep spots anonymised). Private spots are visible only to their owner, with no moderator or admin exception: every spot query, including the admin endpoints, filters on visibility, non-owners receive 404 (not 403) so a private spot does not reveal its existence, and duplicate detection ignores other users' private spots. **\[EDIT\]**

**Reliability**

- Stateless API containers; migrations are backwards-compatible with the previous release.
- Graceful shutdown; request timeouts; DB connection pool limits documented. Neon's free plan keeps only 6 hours of restore history, so schedule a periodic pg\_dump to Cloud Storage and test a restore.

**Quality**

- Lint, format and static typing enforced in CI.
- Coverage target: 80% overall and 100% of authorisation paths. **\[EDIT\]**

## 6. Architecture

```
Mobile browser (Vue + MapLibre GL JS)
     |                 |                     |
     | app, styles,    | map tiles           | HTTPS API calls
     | fonts           | (PMTiles, HTTP      |
     |                 | range requests)     |
     v                 v                     v
Firebase Hosting   Cloud Storage         Cloud Run: FastAPI API (stateless, scales to zero)
                   (public tiles           |            |                |
                   bucket)                 v            v                v
                                     Neon Postgres  Cloud Storage    Pub/Sub topic (Phase 2)
                                     + PostGIS      (photos via            |
                                     (outside GCP,  signed URLs)           v
                                     TLS, pooled)                    Cloud Run worker
                                           ^                        (dead-letter topic on repeated failure)
                                           |                               |
                                           +-------------------------------+

Secret Manager supplies configuration, including the Neon connection strings, to both Cloud Run services.
```

**Stack (proposed defaults)**

| Concern | Choice |
| --- | --- |
| Language / framework | Python 3.12+, FastAPI, Pydantic v2 |
| Persistence | PostgreSQL + PostGIS on Neon, SQLAlchemy 2.0 (async), Alembic migrations |
| Tooling | `uv`, ruff, mypy (or pyright), pre-commit |
| Tests | pytest, httpx AsyncClient, testcontainers (PostGIS image), factory-boy, Schemathesis |
| Frontend | Vue 3 + Vite + MapLibre GL JS with OpenMapTiles tiles and the Positron and Dark Matter styles, kept deliberately minimal |
| Infra | Docker, Terraform, GitHub Actions (Workload Identity Federation to GCP) |
| Observability | structlog (JSON), OpenTelemetry or Prometheus metrics, Cloud Logging and Cloud Monitoring alerts |
| Cloud platform | GCP: Cloud Run (API and worker), Cloud Storage, Pub/Sub, Secret Manager, Artifact Registry; Firebase Hosting for the frontend. Database on Neon (outside GCP) |

## 7. Data model

**users**: `id` UUID PK, `email` unique (citext), `password_hash`, `display_name`, `role` enum (user, moderator, admin), `is_active`, `created_at`.

**refresh\_tokens**: `id`, `user_id` FK, `token_hash`, `expires_at`, `revoked_at`, `replaced_by` (supports rotation and reuse detection).

**spots**: `id` UUID PK, `created_by` FK (nullable, `ON DELETE SET NULL` on account deletion), `name` (3–80 chars), `description` (≤1000), `location` geography(Point, 4326), `spot_type` enum (street, park, plaza, bowl, diy, other), `features` text\[\] (ledge, rail, stairs, gap, manual\_pad, transition, …), `status` enum (published, hidden, removed), visibility enum (public, private; default public), `created_at`, `updated_at`, `deleted_at`.

**spot\_photos**: `id`, `spot_id` FK, `uploader_id` FK (nullable, `ON DELETE SET NULL`), `storage_key`, `content_type`, `size_bytes`, `status` enum (pending\_upload, uploaded, approved, rejected), `ai_tags` jsonb (nullable), `created_at`.

**favourites**: PK (`user_id`, `spot_id`), `created_at`.

**spot\_reports**: `id`, `spot_id`, `reporter_id` (nullable, `ON DELETE SET NULL`), `reason` enum + free text, `status` enum (open, actioned, dismissed), `created_at`, `resolved_by` (nullable, `ON DELETE SET NULL`).

**Indexes**

- GiST on `spots.location`.
- Partial index on `spots(status)` where `status = 'published' AND deleted_at IS NULL`.
- GIN trigram index (`pg_trgm`) on `spots.name` for duplicate detection.
- Unique partial index on `spot_reports(spot_id, reporter_id)` where `status = 'open'`.

## 8. API surface

REST, JSON, versioned under `/v1`. OpenAPI generated by FastAPI is the source of truth for the contract.

| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| POST | /v1/auth/register | none | Rate limited. |
| POST | /v1/auth/login | none | Returns access and refresh tokens. |
| POST | /v1/auth/refresh | refresh token | Rotates; detects reuse. |
| POST | /v1/auth/logout | user | Revokes refresh token. |
| GET | /v1/users/me | user | Profile. |
| DELETE | /v1/users/me | user | Hard-deletes personal data; keeps spots anonymised. |
| GET | /v1/spots | optional | `bbox=minLng,minLat,maxLng,maxLat`, `type`, `features`, `limit`. Rejects oversized bboxes. |
| GET | /v1/spots/nearby | optional | `lat`, `lng`, `radius_m`, cursor pagination. |
| POST | /v1/spots | user | Returns 409 with candidate duplicates unless `confirm_duplicate=true`. |
| GET | /v1/spots/{id} | optional |  |
| PATCH | /v1/spots/{id} | owner/mod |  |
| DELETE | /v1/spots/{id} | owner/mod | Soft delete. |
| PUT / DELETE | /v1/spots/{id}/favourite | user | Idempotent. |
| GET | /v1/users/me/favourites | user | Cursor pagination. |
| POST | /v1/spots/{id}/reports | user | One open report per user per spot. |
| POST | /v1/spots/{id}/photos | user | Returns signed upload URL (Phase 1). |
| POST | /v1/spots/{id}/photos/{photo\_id}/confirm | user | Marks upload complete (Phase 1). |
| GET | /v1/admin/reports | mod | Phase 1. |
| PATCH | /v1/admin/reports/{id} | mod | Action or dismiss a report (Phase 1). |
| POST | /v1/admin/spots/{id}/hide, /remove, /restore | mod | Phase 1. |
| GET | /healthz, /readyz, /metrics | none / internal |  |

**Conventions**: consistent error envelope (`code`, `message`, `details`, `request_id`); keyset (cursor) pagination, never offset; UTC ISO-8601 timestamps; coordinates as `lng, lat` order, documented once and tested.

## 9. Key technical decisions

Each becomes a short ADR in `/docs/adr`. Recommendations are defaults, so override where you disagree. **\[EDIT\]**

| Decision | Recommendation | Alternatives and trade-off |
| --- | --- | --- |
| Auth | Build email/password with JWT access + rotating refresh tokens. | Managed auth (Firebase Authentication, Auth0) is faster and safer in production, but teaches less. If time is short, use managed and document why. |
| Spatial storage | PostGIS `geography(Point, 4326)`. | `geometry` is faster for some operations but needs care with units. `geography` makes metre-based radii simple. |
| Map clustering | Client-side clustering in MapLibre. | Server-side clustering (`ST_ClusterDBSCAN`) is a good Phase 2 experiment for dense areas. |
| Duplicate detection | Deterministic: `ST_DWithin` 30 m + trigram name similarity. | LLM or embedding-based dedupe later; start deterministic so it is testable. |
| Rate limiting | In-memory (slowapi) in Phase 0, Postgres-backed counters in Phase 1. | In-memory limits do not work across multiple Cloud Run instances; document this limitation. Memorystore for Redis is the managed option but sits outside the free tier; a free-tier hosted Redis is the other alternative. |
| Background jobs | Pub/Sub push subscription to a Cloud Run worker, with a dead-letter topic. | Cloud Tasks is simpler for per-job retries. ARQ or Celery with Redis is simpler locally but needs a Redis host. Pub/Sub teaches more about delivery guarantees and dead-lettering. |
| Compute | Cloud Run (managed containers, scales to zero, free tier). | GKE and Compute Engine add cluster or VM operations and cost. Cloud Run scales out per request, so cap max instances and the per-instance DB pool to stay under Postgres connection limits, and expect cold starts when scaled to zero. |
| Navigation | Deep link to native maps (`geo:` / maps URLs). | Embedding routing is out of scope. |
| Soft vs hard delete | Soft delete for spots; hard delete for personal data on account deletion. |  |
| Map tiles | OpenMapTiles-schema vector tiles generated with Planetiler (Greater London extract) as a PMTiles file in a public Cloud Storage bucket, rendered by MapLibre GL JS with the Positron (light) and Dark Matter (dark) styles. | MapTiler Cloud hosts OpenMapTiles tiles ready-made (check its free-plan terms and limits) and is the quickest fallback. Self-hosting means you handle glyphs, sprites and an extract that covers every area where spots might be added. Public OpenStreetMap tile servers have a usage policy that rules out production use; check current terms before relying on them. Every option must show OpenMapTiles and OpenStreetMap attribution. |
| Database | Neon free plan, with PostGIS, pg\_trgm and citext enabled. Use the pooled connection string for the API and the direct connection for migrations. Use the London region (aws-eu-west-2) next to Cloud Run in europe-west2, since the two clouds talk over the public internet. | Cloud SQL keeps everything inside GCP and teaches managed-database operations, but has no always-free tier. Postgres on a free-tier e2-micro VM is zero-cost but self-managed. Neon free-plan limits to verify against current terms: 1 GB storage and 100 compute-hours per project per month, compute suspends after 5 minutes idle, 6-hour restore window, no overage billing. Moving to a paid plan keeps the same connection string. Check Neon's pooling docs for prepared-statement limits with SQLAlchemy and asyncpg. |
| Regions | Cloud Run and Neon both in London (europe-west2 and aws-eu-west-2). Photo bucket in us-central1 to use the Cloud Storage Always Free allowance (Phase 1). | Cloud Run's free tier is a spend-based discount at Tier 1 prices, so a higher-priced region such as London gets somewhat less free usage than the headline figures; at hobby traffic it still fits (check London's tier on the pricing page). A US Cloud Run region would add a transatlantic round trip to every Neon query, which costs more in latency than it saves. Cloud Storage Always Free covers Standard buckets in us-central1, us-east1 and us-west1 only; photos load in the browser via signed URLs, so the extra distance affects image loads, not API calls. A London bucket costs pennies at this scale if you prefer UK data residency. |

## 10. Testing strategy

- **Unit tests** for pure logic: permission policy, duplicate scoring, bbox validation, token rotation rules.
- **Integration tests** against a real PostGIS container via testcontainers: migrations apply cleanly, spatial queries return correct results at boundaries, unique constraints and idempotency hold.
- **API tests** via httpx: every endpoint, including 401/403/404/409/422 paths. Authorisation matrix tested explicitly (anonymous, owner, other user, moderator), including private spots on every read path.
- **Contract tests**: Schemathesis against the generated OpenAPI schema to catch crashes on malformed input.
- **External services** (Cloud Storage, Pub/Sub) mocked at the boundary or run against the Pub/Sub emulator and fake-gcs-server in CI. **\[EDIT\]**
- **Post-deploy smoke test** in the pipeline hitting `/readyz` and a minimal register → create → fetch flow.
- **Load test** (k6 or Locust) in Phase 2 against the seeded 1,000-spot dataset, keeping runs short to conserve Neon compute-hours; record results in the README.

## 11. CI/CD and deployment

**On every pull request**: ruff, formatter check, type check, tests (with coverage gate), Docker build, migration check (apply from scratch and from previous head, optionally rehearsed on a short-lived Neon branch that CI deletes afterwards), dependency vulnerability scan.

**On merge to `main`**: build and tag image, push to Artifact Registry, run migrations as a Cloud Run job (over the direct Neon connection, not the pooler), deploy a new Cloud Run revision with no traffic, run smoke tests against it, then shift traffic (roll back by routing to the previous revision).

**Infrastructure (Terraform)**: a dedicated GCP project, Cloud Run service and job, a private Cloud Storage bucket (signed URLs only), an Artifact Registry repository, Pub/Sub topics and a dead-letter subscription (Phase 2), Secret Manager entries, dedicated service accounts with least-privilege IAM roles, and Cloud Monitoring alert policies. GitHub Actions authenticates through Workload Identity Federation, so no service account keys are stored; restrict the provider to this repository and the main branch, because the repo is public. The database lives outside GCP in a Neon project: create it in the Neon console (or its API) and enable PostGIS, pg\_trgm and citext in the first migration.

**Cost control**: create a Cloud Billing budget with alert thresholds on day one (budgets notify but do not stop spend, so also cap Cloud Run max instances and keep min instances at 0); stay inside the Always Free allowances where possible; delete unused Artifact Registry images; be prepared to tear down environments between demos. The database runs on Neon's free plan, which needs no card and does not bill overages; at a limit, writes or compute stop instead of costing money (§9). The $300 GCP welcome credit lasts 90 days and is only a buffer for anything outside the Always Free allowances. **\[EDIT\]**

Check current limits and which regions qualify on the [Google Cloud Free Tier page](https://docs.cloud.google.com/free) before choosing a region and instance sizes.

**Environments**: local (docker compose) and one deployed environment. A second staging environment is optional.

## 12. Observability and operations

- Structured JSON logs with a request ID propagated through every log line; no PII or tokens in logs. Write JSON to stdout with a severity field so Cloud Logging indexes it.
- Metrics: request rate, error rate, latency histogram per route, DB pool usage, queue depth (Phase 2).
- Cloud Monitoring alert policies: 5xx rate, p95 latency, failing revision startup or health checks, dead-letter subscription backlog, database error rate and query latency measured in the API. Track Neon storage (1 GB free limit) and compute-hour usage in the Neon console.
- A short runbook in `/docs/runbook.md`: how to deploy, roll back, rotate secrets, and investigate a failing readiness probe.

## 13. AI features (Phase 2)

Scoped to one well-defined, testable feature rather than a general chatbot. **\[EDIT\]**

**Recommended: asynchronous photo analysis on upload.** A worker picks up an uploaded photo, calls a vision-capable LLM with structured output, and stores suggested feature tags, a basic content-safety verdict and a confidence score in `spot_photos.ai_tags`. Suggestions are never applied silently: the contributor confirms them, and unsafe content is auto-hidden pending moderator review.

Requirements:

- Structured output validated against a schema; invalid responses are retried then dead-lettered.
- A small hand-labelled evaluation set (20–30 images) and a script that reports accuracy, so changes can be measured rather than guessed.
- Cost and latency logged per call; a configurable daily spend cap.
- Prompt-injection awareness: image text and user-supplied descriptions are treated as untrusted input and never given tool access.

**Stretch: natural-language search** ("flat ledges near Hackney") using embeddings in pgvector (available on Neon) combined with the spatial filter.

## 14. Frontend (deliberately minimal)

The frontend exists to make the backend demonstrable. Keep it to: a full-screen MapLibre GL JS map (Positron in light mode, Dark Matter in dark mode) with clustered markers, a bottom sheet for spot details, an add-spot flow (drop pin → form, with a public/private toggle), login/register, favourites list, and a Navigate button. No design polish beyond mobile usability. Regenerate the frontend from scratch against this API contract, generating a typed client from the OpenAPI schema; the existing Vue code is reference only. The agent may generate most of it; review it for API-contract correctness only.

**Map tiles and styles.** Generate OpenMapTiles-schema vector tiles with Planetiler for a Greater London extract and write them to a PMTiles file. Upload it to a public Cloud Storage bucket with CORS and range requests enabled, and read it in MapLibre through the PMTiles protocol. Host the Positron and Dark Matter style files, sprites and font glyphs as static files on Firebase Hosting, and switch styles with the browser's colour scheme. Tiles are static data refreshed by hand; they are not part of the API's request path. Keep the style licence notices (BSD-3-Clause code, CC-BY cartography) and show © OpenMapTiles and © OpenStreetMap contributors in the map's attribution control.

## 15. Delivery plan

**Day 1**

1. Repo scaffold: `uv`, ruff, mypy, pre-commit, Makefile (`make check`), docker compose with PostGIS.
2. Schema and first Alembic migration; seed script for 1000 synthetic spots.
3. Auth (FR-1) with tests.
4. Spots CRUD and spatial queries (FR-2 to FR-5) with tests.

**Day 2** 5. Duplicate detection, favourites, reports (FR-6 to FR-8). 6. Dockerfile, GitHub Actions CI, health endpoints (FR-12). 7. Terraform and first deploy; smoke test. 8. Wire minimal frontend; README and first ADRs.

**Days 3+**: Phase 1 and 2 items in the order of §3, each as an independent, shippable increment.

## 16. Risks

| Risk | Mitigation |
| --- | --- |
| Scope creep into frontend polish | Frontend budget capped (§14); backend acceptance criteria come first. |
| Terraform/GCP setup consumes Day 2 | Deploy by hand to Cloud Run with the gcloud CLI first; codify in Terraform in Phase 1. |
| PostGIS learning curve | Write the spatial tests first; keep queries in one repository module. |
| Agent produces plausible but wrong code (especially auth and SQL) | Test-first for authorisation and spatial logic; human review of migrations, auth, IAM and IaC. |
| Cloud cost surprise | Billing budget alerts (alerts do not cap spend), max-instances cap on Cloud Run, free-tier-eligible resources, teardown plan. |
| User-generated content abuse | Rate limits, reports, moderator tools, async screening. |
| Neon free-plan limits (1 GB storage, 100 compute-hours, cold starts) | Seed only 1,000 spots (a small fraction of the 1 GB limit) and check database size afterwards; keep load-test runs short to conserve compute-hours; measure and document cold-start latency; upgrade to a pay-per-use plan if a limit is hit. |
| Backups on Neon's free plan (6-hour restore window) | Scheduled pg\_dump to Cloud Storage (Cloud Scheduler triggering a Cloud Run job); test a restore before relying on it. |

## 17. Review decisions

| Question | Decision |
| --- | --- |
| Private spots? | Yes. Each spot is public (default) or private; private spots are visible only to their owner and never to moderators (FR-13). |
| Email verification in Phase 0? | Deferred. Revisit before opening registration widely. |
| Maps provider and tile style? | MapLibre GL JS with OpenMapTiles tiles, styled with Positron (light) and Dark Matter (dark) (§9, §14). |
| Existing Vue frontend? | Regenerate against this API contract; the old code is reference only (§14). |
| Public or private GitHub repo? | Existing repo, public. Audit history for secrets and enable secret scanning (§5, §11). |
| Region and domain? | London: Cloud Run in europe-west2 and Neon in aws-eu-west-2; photo bucket in a US free-tier region (§9). No domain chosen yet. |
| Is Neon's free plan enough? | Seed data reduced to 1,000 spots, which fits easily; revisit if a limit is hit (§16). |

**Still open:** custom domain, and how wide the tile extract should be (Greater London to start).

## Appendix A: Working agreements for AI agents

These can be copied into an agent rules file (e.g. `AGENTS.md` or the IDE's equivalent) so every agent session starts with the same constraints.

- This document is the source of truth. If an implementation requires deviating from it, propose a spec change instead of silently diverging.
- Work in small, reviewable increments: one functional requirement (or fewer) per change set, each with tests.
- Write the tests for authorisation and spatial queries before the implementation.
- Never edit a migration that has already been applied; add a new one.
- Never commit secrets, tokens or real credentials. Use `.env.example` for configuration shape.
- Do not add dependencies without stating why and recording it in the PR description.
- Run `make check` (lint, types, tests) and report the result before declaring work complete.
- Humans review all migrations, authentication code, IAM policies and Terraform before merge.
- Prefer boring, well-documented libraries over clever ones; explain any non-obvious design choice in a code comment or ADR.
