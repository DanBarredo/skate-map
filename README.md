# SkateMap

A mobile-first map for discovering, sharing, and saving skate spots.

- **Backend:** Python 3.12+, FastAPI, async SQLAlchemy 2.0 (`asyncpg`), Alembic, PostgreSQL + PostGIS
- **Frontend:** Vue 3 + Vite + MapLibre GL JS (OpenMapTiles, Positron / Dark Matter)
- **Spec:** [`docs/spec.md`](docs/spec.md)

## Backend Setup (Local)

**Prerequisites:** Docker Desktop (or Docker Engine), [`uv`](https://docs.astral.sh/uv/), Python 3.12+, and `make`.

Run these commands from the repository root:

1. **Create or update your env file** (if you had an older `.env`, ensure `DATABASE_URL` uses the `postgresql+asyncpg://` scheme):
   ```sh
   cp backend/.env.example backend/.env
   ```

2. **Install dependencies:**
   ```sh
   cd backend && uv sync --all-groups && cd ..
   ```

3. **Start the local PostGIS database:**
   ```sh
   docker compose up -d database
   ```

4. **Apply database migrations:**
   ```sh
   make migrate
   ```

5. **Seed 1,000 synthetic Greater London spots (optional, idempotent):**
   ```sh
   make seed
   ```

6. **Run the API server (with hot reload):**
   ```sh
   make dev
   ```
   The API listens on `http://localhost:8000` (interactive OpenAPI docs at `http://localhost:8000/docs`, schema at `http://localhost:8000/openapi.json`).

   > **Note (PR 0 status):** Only the core foundation, schema, policy layer, and spot repository are in place so far. No `/v1` feature endpoints or `/healthz`/`/readyz` routes are mounted yet (coming in PR 1 and PR 2).

### Common Backend Commands

| Command | Description |
| --- | --- |
| `make dev` | Start PostGIS container and run FastAPI with `--reload` on port `8000` |
| `make migrate` | Apply Alembic migrations to `head` |
| `make seed` | Idempotently seed 1,000 synthetic spots |
| `make test` | Run pytest suite (requires Docker running for PostGIS `testcontainers`) |
| `make check` | Run `ruff check`, `ruff format --check`, `mypy`, and `pytest` with 80% coverage gate |
| `make format` | Auto-fix lint issues and format with Ruff |

### Inspecting the Database Manually

```sh
docker exec -it skate-map-db psql -U postgres -d skate_map
```

Useful quick checks inside `psql`:
```sql
\dt                                  -- list tables
\di                                  -- verify GiST, GIN, and partial indexes
SELECT count(*) FROM spots;          -- should be 1000 after `make seed`
```

> **macOS note:** If `testcontainers` fails to mount `~/.docker/run/docker.sock`, `backend/tests/conftest.py` sets `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/var/run/docker.sock` automatically. Alternatively, point tests at the running Compose DB:
> ```sh
> TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/skate_map make test
> ```

## Frontend Setup

Run from `frontend/`:

```sh
cd frontend
npm install
npm run dev    # dev server with hot reload (http://localhost:5173)
npm run build  # type-check and production build
```

> The current `frontend/src/` is an un-wired prototype using sample data. It will be regenerated against the FastAPI OpenAPI contract once the Phase 0 backend endpoints are implemented.
