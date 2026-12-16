# Skate Map Authentication & API Security Checklist

## Goal
Secure the app API so that only authenticated app users can access protected routes, while keeping the Starlette admin panel available without app-user JWT auth.

---

## Phase 1: Separate App Auth from Admin Auth

- [x] Confirm the app user auth model is separate from the admin auth model.
- [x] Keep the Starlette admin panel using session-based/admin authentication.
- [x] Keep the API using JWT-based authentication for app users.
- [x] Ensure no admin auth logic is reused for the public API routes.

Status check:
- The admin auth flow is implemented in `backend/app/admin/auth.py` via `SettingsAuthProvider`, which stores the logged-in admin in the session and uses `request.session`.
- The app API layer is separate from that flow and is not yet enforcing JWT auth on routes.
- This separation is consistent with the desired architecture.

## Phase 2: Configure JWT Settings

- [x] Add JWT configuration values to the app settings file.
- [x] Confirm the app includes `JWT_SECRET_KEY`.
- [x] Confirm the app includes `JWT_ALGORITHM`.
- [x] Confirm the app includes `JWT_EXPIRATION_SECONDS`.
- [x] Make sure the JWT settings are loaded from environment variables.

Status check:
- `backend/app/config.py` includes `jwt_secret_key`, `jwt_algorithm`, and `jwt_expiration_seconds` with defaults and environment loading via `pydantic-settings`.
- The admin auth provider uses the same settings object for login credentials, but this is separate from app-user JWT auth.
- The project is set up for JWT configuration, but the authentication logic itself still needs to be implemented.

## Phase 2.5: Required JWT Authentication Implementation Pieces Still Missing

- [ ] Add a JWT token generation utility for app users.
- [ ] Add a JWT token verification utility for app users.
- [ ] Add a `HTTPBearer`-based security dependency for protecting API routes.
- [ ] Create a `get_current_user()` dependency that reads the bearer token and loads the current user from the database.
- [ ] Ensure the dependency raises `401 Unauthorized` for missing, invalid, or expired tokens.
- [ ] Add a login endpoint that validates credentials and returns a JWT.
- [ ] Add the app user model and auth flow needed to match the JWT claims to a real user row.
- [ ] Add a dependency or middleware that keeps the admin session flow isolated from the JWT app API flow.
- [ ] Confirm the project has the required JWT libraries available in the environment for custom token handling.
- [ ] If implementing manual JWT handling rather than using `fastapi-users` fully, confirm the project includes the JWT library needed for signing and verification (for example `python-jose` or `PyJWT`).
- [ ] Add a check to ensure protected routes require `Depends(get_current_user)` and public auth routes do not.

Notes:
- The project already includes `fastapi-users[sqlalchemy,jwt]` in `backend/pyproject.toml`, which is a good sign for JWT support.
- However, the actual app-user login and token verification dependency layer still needs to be implemented before the API can be secured.

## Phase 3: Create Auth Dependency

- [ ] Create a shared dependency module, such as `backend/app/dependencies.py`.
- [ ] Create `get_current_user()` dependency to read the bearer token from the Authorization header.
- [ ] Validate the token signature and expiry.
- [ ] Extract the user ID or user identifier from the token payload.
- [ ] Query the database for the authenticated user.
- [ ] Raise a `401 Unauthorized` error when the token is missing, invalid, or expired.
- [ ] Raise a `404` or `401` if the user no longer exists.
- [ ] Return the authenticated `User` object for downstream route access.

## Phase 4: Add Login / Token Generation Flow

- [ ] create a login endpoint for app users.
- [ ] Accept app user credentials (username or email + password).
- [ ] Verify the password against the stored hashed password.
- [ ] Generate a JWT token containing the user identifier.
- [ ] Return the token in the API response.
- [ ] Keep the admin login flow completely separate from the app login flow.

## Phase 5: Protect the API Routes

- [ ] Apply `Depends(get_current_user)` to all routes that should require authentication.
- [ ] Protect all spots mutation routes:
  - [ ] `POST /spots/`
  - [ ] `PUT /spots/{spot_id}`
  - [ ] `DELETE /spots/{spot_id}`
- [ ] Protect all favourites routes:
  - [ ] `GET /favourites/`
  - [ ] `POST /favourites/{spot_id}`
  - [ ] `DELETE /favourites/{spot_id}`
- [ ] Protect any user profile mutation routes.
- [ ] Keep public auth endpoints unauthenticated:
  - [ ] register user
  - [ ] login user
  - [ ] maybe password reset routes if added later
- [ ] Do not require JWT auth for the Starlette admin panel.

## Phase 6: Add Authorization Checks

- [ ] Confirm the current user can only access their own profile data when appropriate.
- [ ] Confirm a user cannot update or delete another user’s data.
- [ ] Confirm a user cannot modify another user’s favourites.
- [ ] Confirm a user cannot update another user’s created spots unless admin logic is explicitly allowed.
- [ ] Add `403 Forbidden` responses when a user is authenticated but not allowed to perform the action.
- [ ] Keep admin users separate from app users for privileged operations.

## Phase 7: Standardise Error Responses

- [ ] Add a consistent global response format for auth failures.
- [ ] Return a consistent `ApiResponse`-style envelope for unauthorized requests.
- [ ] Ensure failed auth responses include a `request_id`.
- [ ] Ensure failed auth responses include `status_code`.
- [ ] Ensure failed auth responses include `errors` list.
- [ ] Ensure failed auth responses set `data` to `null`.

## Phase 8: Validate the Security Flow

- [ ] Test a request without a token to a protected route and expect `401`.
- [ ] Test a request with an invalid token and expect `401`.
- [ ] Test a request with a valid token and expect success.
- [ ] Test a request using a valid login to generate a token and call a protected route successfully.
- [ ] Test a user trying to access another user’s data and expect `403` or `404` depending on route design.
- [ ] Verify admin panel login still works without a JWT token.
- [ ] Verify admin panel is not blocked by API auth middleware.

## Phase 9: Add Automated Tests

- [ ] Create auth tests for protected endpoints.
- [ ] Add tests for unauthenticated access returning `401`.
- [ ] Add tests for valid token access returning `200` or `201`.
- [ ] Add tests for forbidden ownership scenarios returning `403`.
- [ ] Add tests for admin access not requiring app JWT auth.
- [ ] Add tests for login token generation and expiry.

## Phase 10: Documentation & Final Review

- [ ] Document the API auth model in the backend README.
- [ ] Document the difference between app auth and admin auth.
- [ ] Add examples for passing a Bearer token in API requests.
- [ ] Confirm the project is using separate auth patterns for the two user types.
- [ ] Review routes and confirm all protected app APIs require auth.
- [ ] Review the admin panel and confirm it remains exempt from app API auth.

---

## Final Notes

- Keep app authentication separate from admin authentication.
- Use JWT for API access and session-based auth for dashboard access.
- Protect all mutating app endpoints.
- Start with a single `get_current_user` dependency and expand from there.
- Add tests early to prevent auth regressions.
