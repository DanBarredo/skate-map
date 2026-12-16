---
trigger: glob
globs: "tests/**, **/test_*.py, **/conftest.py"
description: "Testing rules for SkateMap: test-first for authorisation and spatial logic, real PostGIS, authorisation matrix, no weakened tests."
---

# Testing rules (§10)

- Write tests for authorisation and spatial logic before the implementation.
- Use a real PostGIS database via testcontainers for anything touching SQL, constraints, migrations or spatial queries. Mock only external boundaries: Cloud Storage, Pub/Sub, LLM calls, email.
- Every endpoint is tested for its happy path and its 401, 403, 404, 409 and 422 paths.
- Authorisation matrix: test anonymous, owner, other user and moderator on every read path, including private spots in viewport search, nearby search, single read, favourites and duplicate detection. A private spot must return 404 to everyone except its owner, moderators included.
- Spatial tests cover: `lng, lat` argument order, bounding-box edges, radius edges, oversized bounding boxes rejected, and the 30 m duplicate threshold.
- Idempotency tests: repeating a favourite or unfavourite request leaves the same state.
- Never delete, skip, xfail or loosen a failing test to make the suite pass. Fix the cause, or stop and ask.
- Tests must be deterministic: no reliance on wall-clock time, ordering without ORDER BY, or network access.
- Use factories (factory-boy) for data. Keep one behaviour per test with a name that states it.
- Coverage targets: 80% overall and 100% of authorisation paths.
- Schemathesis runs against the generated OpenAPI schema in CI; fix crashes on malformed input rather than excluding endpoints.
