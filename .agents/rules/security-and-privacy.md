---
trigger: model_decision
description: "Apply when writing or changing authentication, authorisation, permissions, tokens, uploads, rate limiting, logging, or anything involving private spots or user data."
---

# Security and privacy rules (§5)

## Private spots
- Visible only to their owner. No moderator or admin exception, including admin endpoints.
- Non-owners get 404 (not 403) so a private spot does not reveal its existence.
- Duplicate detection, search, nearby, favourites and reports must all respect visibility. Favourites of a spot that turns private disappear for everyone but the owner.
- Making a spot private closes its open reports.

## Authentication
- Passwords: argon2id. Access tokens: 15 minutes. Refresh tokens: rotated on use, stored hashed, with reuse detection that revokes the chain.
- Email verification is deferred. Do not build it unless asked.

## Authorisation
- One policy layer decides access. Handlers call it; they do not re-implement checks.
- Any change to the policy layer needs a matching authorisation-matrix test change.

## Input and uploads
- Validate uploads by content type and magic bytes; cap at 5 MB; store under randomised keys in a private bucket; hand out signed URLs only.
- Rate limit auth and write endpoints.
- Treat user-supplied text, filenames and image contents as untrusted, including anything passed to an LLM.

## Data handling
- Collect only email and display name. Never store user location.
- No PII, tokens, passwords or connection strings in logs, error messages or test fixtures.
- Secrets come from Secret Manager via environment variables. Never hard-code or commit them; the repository is public.
- Map each change to the relevant OWASP API Security Top 10 item when it touches an endpoint.
