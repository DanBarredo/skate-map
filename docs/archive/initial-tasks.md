# Initial Backend Tasks — Sk8-Mapper FastAPI

## Overview
This document outlines the immediate action plan to scaffold the FastAPI backend following the architecture of separate admin and app users, using:
- **fastapi-users** for app user authentication (JWT)
- **starlette-admin** for admin dashboard (separate auth)
- **sqlmodel** for ORM
- **alembic** for migrations

---

## Phase 1: Fix Core Configuration

### 1.1 Create `.env.example`
- [x] Template for all required environment variables
- [x] No secrets exposed (placeholder values only)
- **File location:** `backend/.env.example`

**Contents should include:**
```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/skate_map

# JWT (for fastapi-users app auth)
JWT_SECRET_KEY=your-super-secret-key-change-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRATION_SECONDS=3600

# Admin dashboard (for starlette-admin auth)
ADMIN_USERNAME=admin
ADMIN_PASSWORD=secure-admin-password

# App config
DEBUG=True
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

### 1.2 Create `.env` (local development)
- [x] Copy from `.env.example` and fill with local values
- [x] **Never commit to git** (should be in .gitignore)
- [x] For local dev: PostgreSQL URL pointing to localhost:5432

**Note:** This file already exists but is empty — populate it with values.

### 1.3 Populate `app/config.py`
- [x] Create Settings class using pydantic-settings
- [x] Load environment variables
- [x] Provide defaults for optional values
- [x] **File location:** `backend/app/config.py`

**Should define:**
- `DATABASE_URL` — PostgreSQL connection string
- `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_EXPIRATION_SECONDS` — for fastapi-users
- `ADMIN_USERNAME`, `ADMIN_PASSWORD` — for starlette-admin
- `DEBUG` — app debug mode
- `CORS_ORIGINS` — allowed CORS origins (list)

### 1.4 Populate `app/database.py`
- [x] SQLModel engine setup
- [x] SessionLocal factory
- [x] Base class for SQLModel
- [x] Database initialization function (creates tables)
- [x] **File location:** `backend/app/database.py`

**Should provide:**
```python
# engine: SQLAlchemy engine
# SessionLocal: Session factory for dependency injection
# Base: Base class for all SQLModel models
# init_db(): Function to create all tables
```

---

## Phase 2: Separate User Models

### 2.1 Create App User Model (fastapi-users)
- [x] `backend/app/modules/users/models.py`
- [x] Define User model using fastapi-users BaseUser
- [x] Fields: `id`, `username`, `email`, `hashed_password`, `created_at`

**Note:** fastapi-users handles password hashing automatically via BaseUser.

### 2.2 Create Admin User Model (separate)
- [x] `backend/app/modules/admin/models.py`
- [x] Define Admin model (NOT using fastapi-users)
- [x] Fields: `id`, `username`, `hashed_password`, `created_at`, `is_superuser` (optional)
- [x] Manual password hashing using passlib/bcrypt
- [ ] **Separate table from app users**

**Key difference:** Admin users are for dashboard access only, not API users.

### 2.3 Create Spot Model
- [x] `backend/app/modules/spots/models.py`
- [x] Fields: `id`, `name`, `type` (enum), `lat`, `lng`, `description`, `created_by_id` (FK to User), `created_at`, `updated_at`
- [x] Include geospatial fields for PostGIS queries

### 2.4 Create Favorite Model
- [x] `backend/app/modules/favorites/models.py`
- [x] Junction table linking User → Spot
- [x] Fields: `id`, `user_id` (FK), `spot_id` (FK), `created_at`
- [x] Unique constraint on (user_id, spot_id) to prevent duplicates

---

## Phase 3: Schemas & Validation

### 3.1 Create User Schemas
- [x] `backend/app/modules/users/schemas.py`
- [x] `UserRegister` — for signup (email, username, password)
- [x] `UserLogin` — for login (username/email + password)
- [x] `UserResponse` — for API responses (exclude password)

### 3.2 Create Spot Schemas
- [x] `backend/app/modules/spots/schemas.py`
- [x] `SpotCreate` — for POST requests
- [x] `SpotUpdate` — for PUT requests
- [x] `SpotResponse` — for API responses (includes creator info)

### 3.3 Create Favorite Schemas
- [x] `backend/app/modules/favorites/schemas.py`
- [x] `FavoriteCreate` — for adding to favorites
- [x] `FavoriteResponse` — for API responses

---

## Phase 4: Authentication Strategy

### 4.1 Set Up fastapi-users (App Users)
- [ ] Create user manager class for fastapi-users
- [ ] Define authentication backend (JWT)
- [ ] Create fastapi-users router (register, login, logout)
- [ ] **File location:** `backend/app/modules/users/routes.py`

**Endpoints created automatically:**
- `POST /auth/register` — User registration
- `POST /auth/login` — User login (returns JWT token)
- `POST /auth/logout` — Logout (optional)

### 4.2 Set Up starlette-admin Auth (Admin Users)
- [ ] Create `AdminAuth` class extending `starlette_admin.auth.AuthenticationBackend`
- [ ] Implement `login()` method to verify admin username/password
- [ ] Implement `is_authenticated()` to check session
- [ ] **File location:** `backend/app/admin/auth.py`

**Key:**
- Admin auth is session-based (cookies), not JWT
- Separate from app user JWT auth
- No conflict between the two systems

### 4.3 Create Dependency Functions
- [ ] `backend/app/dependencies.py`
- [ ] `get_db()` — FastAPI dependency for database sessions
- [ ] `get_current_user()` — Extract user from JWT token
- [ ] `get_admin_user()` — Extract admin from session (optional for API-side)

---

## Phase 5: Admin Dashboard Configuration

### 5.1 Register Models with starlette-admin
- [ ] `backend/app/admin/views.py`
- [ ] Register `User` model admin view (manage app users)
- [ ] Register `Admin` model admin view (manage admin users)
- [ ] Register `Spot` model admin view (verify/moderate spots)
- [ ] Register `Favorite` model admin view (view/manage favorites)

**Configuration:**
- Column visibility (hide passwords)
- List filters (type, created_at, is_verified)
- Permissions (admin-only create/delete/edit)

### 5.2 Mount Admin Panel
- [ ] In `app/main.py`, mount starlette-admin at `/admin`
- [ ] Attach `AdminAuth` backend
- [ ] Set up admin session middleware

---

## Phase 6: API Routes

### 6.1 Create Spots API
- [ ] `backend/app/modules/spots/routes.py`
- [ ] `GET /api/spots` — List all verified spots (pagination, filters)
- [ ] `GET /api/spots/{id}` — Get single spot
- [ ] `GET /api/spots/nearby?lat=51.5&lng=-0.1&radius=100` — Nearby spots
- [ ] `POST /api/spots` — Create spot (auth required)
- [ ] `PUT /api/spots/{id}` — Update spot (creator/admin only)
- [ ] `DELETE /api/spots/{id}` — Delete spot (creator/admin only)

### 6.2 Create Favorites API
- [ ] `backend/app/modules/favorites/routes.py`
- [ ] `GET /api/favorites` — List user's favorites (auth required)
- [ ] `POST /api/favorites/{spot_id}` — Add to favorites (auth required)
- [ ] `DELETE /api/favorites/{spot_id}` — Remove from favorites (auth required)

### 6.3 Create Users API (Profile)
- [ ] `backend/app/modules/users/routes.py` (extend)
- [ ] `GET /api/users/me` — Get current user profile (auth required)
- [ ] `PUT /api/users/me` — Update profile (auth required)

### 6.4 Mount All Routers
- [ ] In `app/main.py`, register all routers with `/api` prefix
- [ ] Ensure proper router order (don't mount `/admin` under `/api`)

---

## Phase 7: Database Migrations

### 7.1 Initialize Alembic
- [ ] Run `alembic init backend/migrations` (if not already done)
- [ ] Update `alembic.ini` with database URL from config
- [ ] Update `migrations/env.py` to use SQLModel Base class

### 7.2 Create Initial Migration
- [ ] Run `alembic revision --autogenerate -m "Initial schema"`
- [ ] Verify migration includes all models (User, Admin, Spot, Favorite)
- [ ] Review generated SQL

### 7.3 Apply Migrations
- [ ] Run `alembic upgrade head` to create database tables
- [ ] Verify PostgreSQL has all tables created

---

## Phase 8: Testing & Local Development

### 8.1 Set Up Pytest Fixtures
- [ ] `backend/tests/conftest.py`
- [ ] Test database fixture (SQLite in-memory for speed)
- [ ] FastAPI test client fixture
- [ ] Sample user/spot fixtures

### 8.2 Write Initial Tests
- [ ] `backend/tests/test_auth.py` — Auth endpoint tests
- [ ] `backend/tests/test_spots.py` — Spots CRUD tests
- [ ] `backend/tests/test_nearby.py` — Nearby search tests
- [ ] `backend/tests/test_favorites.py` — Favorites tests

### 8.3 Create docker-compose.yml
- [ ] Root-level `docker-compose.yml` for PostgreSQL
- [ ] Use port 5432 (standard)
- [ ] Environment variables for credentials
- [ ] Volume for data persistence

**Command:** `docker-compose up -d` to start PostgreSQL

### 8.4 Local Development Setup
- [ ] Update `.env` with local database URL
- [ ] Run migrations: `alembic upgrade head`
- [ ] Start backend: `uvicorn app.main:app --reload`
- [ ] Backend runs at `http://localhost:8000`
- [ ] Swagger UI at `http://localhost:8000/docs`
- [ ] Admin panel at `http://localhost:8000/admin`

---

## Phase 9: Documentation

### 9.1 Create Backend README
- [ ] `backend/README.md`
- [ ] Installation instructions (Python 3.12+)
- [ ] Environment setup (.env from .env.example)
- [ ] How to run locally (uvicorn)
- [ ] How to run migrations (alembic)
- [ ] API documentation (reference to /docs)

### 9.2 Create Architecture Documentation
- [ ] `docs/ARCHITECTURE.md`
- [ ] Explain app users vs admin users separation
- [ ] Explain fastapi-users + starlette-admin setup
- [ ] Database schema overview
- [ ] API endpoint summary

### 9.3 Add CORS Configuration Documentation
- [ ] Note that frontend runs on `localhost:5173` (Vite dev)
- [ ] Backend configured to allow this origin
- [ ] Update for production URLs

---

## Directory Structure After Completion

```
skate-map/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI app + route registration
│   │   ├── config.py                  # Settings (populated)
│   │   ├── database.py                # SQLAlchemy + SQLModel (populated)
│   │   ├── dependencies.py            # get_db, get_current_user
│   │   ├── modules/
│   │   │   ├── users/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── models.py          # App User model (fastapi-users)
│   │   │   │   ├── schemas.py         # Pydantic schemas
│   │   │   │   └── routes.py          # Auth endpoints
│   │   │   ├── spots/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── models.py          # Spot model
│   │   │   │   ├── schemas.py
│   │   │   │   └── routes.py          # CRUD endpoints
│   │   │   ├── favorites/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── models.py          # Favorite model
│   │   │   │   ├── schemas.py
│   │   │   │   └── routes.py
│   │   │   └── admin/
│   │   │       ├── __init__.py
│   │   │       ├── models.py          # Admin User model (separate)
│   │   │       ├── auth.py            # AdminAuth backend
│   │   │       └── views.py           # starlette-admin registration
│   │   └── utils/
│   │       ├── __init__.py
│   │       └── security.py            # JWT, password hashing utilities
│   ├── migrations/
│   │   ├── alembic.ini                # Alembic config
│   │   ├── env.py                     # Migration environment
│   │   ├── script.py.mako             # Migration template
│   │   └── versions/                  # Migration files
│   ├── tests/
│   │   ├── conftest.py                # Pytest fixtures
│   │   ├── test_auth.py
│   │   ├── test_spots.py
│   │   ├── test_favorites.py
│   │   └── test_nearby.py
│   ├── .env                           # Local dev secrets (not in git)
│   ├── .env.example                   # Template (in git)
│   ├── README.md                      # Backend setup guide
│   ├── pyproject.toml                 # Dependencies
│   └── main.py                        # Entry point: uvicorn app.main:app
├── docs/
│   ├── initial-tasks.md               # This file
│   └── ARCHITECTURE.md                # Architecture overview (to be created)
├── docker-compose.yml                 # PostgreSQL container
└── frontend/
    └── [Vue app files]
```

---

## Verification Checklist

After each phase, verify:

- [ ] **Phase 1:** `.env` populated, `app/config.py` loads settings without errors, `app/database.py` connects to PostgreSQL
- [ ] **Phase 2:** Models defined, no import errors, SQLModel Base properly inherited
- [ ] **Phase 3:** Pydantic schemas validate correctly
- [ ] **Phase 4:** `uvicorn app.main:app --reload` starts without auth errors
- [ ] **Phase 5:** Access `http://localhost:8000/admin` and admin login works
- [ ] **Phase 6:** `http://localhost:8000/docs` shows all API endpoints
- [ ] **Phase 7:** `alembic upgrade head` creates all tables in PostgreSQL
- [ ] **Phase 8:** `pytest` runs and all tests pass
- [ ] **Phase 9:** README clear, docs complete

---

## Quick Start Commands

```bash
# Install dependencies
uv sync

# Create PostgreSQL container
docker-compose up -d

# Set up environment
cp .env.example .env
# Edit .env with local values

# Run migrations
alembic upgrade head

# Start backend (with hot reload)
uvicorn app.main:app --reload

# Run tests
pytest

# Access services
# API docs: http://localhost:8000/docs
# Admin panel: http://localhost:8000/admin
# GraphQL (if added later): http://localhost:8000/graphql
```

---

## Notes

- **Two User Systems:** App users (fastapi-users JWT) ≠ Admin users (starlette-admin session)
- **No Conflict:** Each system is independent; no overlap in code paths
- **Geospatial:** Using GeoAlchemy2 for PostGIS queries on lat/lng fields
- **Migrations:** Alembic tracks schema changes; never modify directly
- **Testing:** Use pytest-asyncio for async endpoint testing
- **Frontend:** Will connect to `/api/auth`, `/api/spots`, `/api/favorites` at `localhost:8000`
