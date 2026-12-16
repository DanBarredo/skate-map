---
name: add-endpoint
description: "Adds or changes a REST endpoint following the SkateMap API conventions, with schemas, authorisation, error envelope, pagination, tests and a regenerated frontend client. Use when adding an API route from the spec's section 8 table."
---

# Add an endpoint

Take the endpoint's row from the §8 API table as the contract. If the row is missing or unclear, stop and propose a spec change first.

1. **Schemas.** Define Pydantic v2 request and response models. Coordinates are `lng, lat`. Timestamps are UTC ISO-8601.
2. **Route.** Place it under `/v1`. Use the shared authorisation dependency from the policy layer. Do not write access checks inline.
3. **Data access.** Read spots only through the repository functions that apply visibility, status and soft-delete filters. A private spot returns 404 to everyone but its owner, moderators included.
4. **Conventions.**
   - Errors use the envelope: `code`, `message`, `details`, `request_id`.
   - List endpoints use keyset (cursor) pagination with a maximum page size.
   - PUT and DELETE for favourites are idempotent.
   - Bounding-box endpoints reject oversized boxes.
   - Auth and write endpoints are rate limited.
5. **Tests.** Cover happy path, 401, 403, 404, 409 and 422. Add the full authorisation matrix (anonymous, owner, other user, moderator), including private spots. Write the authorisation tests first.
6. **Contract.** Confirm the generated OpenAPI schema matches §8, then regenerate the frontend's typed client.
7. **Verify.** Run `make check` and report the result.
8. **Docs.** Update the endpoint list in the README. Flag anything needing human review (authorisation changes in particular).
