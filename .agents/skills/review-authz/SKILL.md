---
name: review-authz
description: "Read-only audit of authorisation and privacy across all SkateMap endpoints and repository functions, producing a role-by-endpoint matrix and a list of gaps. Use before merging auth changes, before a release, or when asked to review access control or private spots."
---

# Authorisation review

This is a review only. Do not change code. Produce a report and stop.

1. **Inventory.** List every route and every repository function that reads or writes spots, photos, favourites, reports or users.
2. **Build the matrix.** For each endpoint, record what anonymous, owner, other user and moderator can do, and name the test that proves it. Mark missing proof as a gap.
3. **Check these invariants:**
   - Private spots are visible only to their owner, with no moderator or admin exception, including admin endpoints.
   - Non-owners get 404, not 403, for private spots.
   - Viewport search, nearby search, single read, favourites, reports and duplicate detection all respect visibility.
   - Making a spot private hides it from other users' favourites and closes its open reports.
   - Ownership checks exist on update, delete and photo operations.
   - Moderator actions apply to public spots only.
   - Access checks go through the policy layer, with none inline in handlers.
   - Refresh tokens rotate with reuse detection; passwords use argon2id.
   - Nothing logs tokens or PII, and user location is never stored.
4. **Report** as a table (endpoint, anonymous, owner, other user, moderator, evidence) followed by a prioritised list of gaps, each with the file and line and a suggested test.
5. **Do not fix.** Offer to implement the fixes with `/implement-fr` afterwards.
