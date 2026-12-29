"""Pytest configuration and real PostGIS database fixtures (§10)."""

import os
from collections.abc import AsyncGenerator, Generator
from pathlib import Path

import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from testcontainers.community.postgres import PostgresContainer

from app.config import Settings
from app.database import create_async_db_engine, create_session_factory

BACKEND_ROOT = Path(__file__).resolve().parent.parent
ALEMBIC_INI = BACKEND_ROOT / "migrations" / "alembic.ini"
POSTGIS_IMAGE = "postgis/postgis:15-3.3"


def _to_asyncpg_url(url: str) -> str:
    if url.startswith("postgresql+asyncpg://"):
        return url
    if url.startswith("postgresql+psycopg2://"):
        return url.replace("postgresql+psycopg2://", "postgresql+asyncpg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


def build_alembic_config(database_url: str) -> Config:
    """Build an Alembic Config pointing at the given async database URL."""
    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", _to_asyncpg_url(database_url))
    return cfg


@pytest.fixture(scope="session")
def postgis_url() -> Generator[str, None, None]:
    """Provide a real PostGIS database URL via TEST_DATABASE_URL or testcontainers."""
    env_url = os.getenv("TEST_DATABASE_URL")
    if env_url:
        yield _to_asyncpg_url(env_url)
        return

    # Docker Desktop on macOS exposes a host symlink at ~/.docker/run/docker.sock
    # which cannot be bind-mounted into the Linux VM; point Ryuk at /var/run/docker.sock.
    os.environ.setdefault("TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE", "/var/run/docker.sock")

    with PostgresContainer(POSTGIS_IMAGE, driver="asyncpg") as container:
        yield _to_asyncpg_url(container.get_connection_url())


@pytest.fixture(scope="session")
def migrated_postgis_url(postgis_url: str) -> str:
    """Apply Alembic migrations once on the session PostGIS container."""
    cfg = build_alembic_config(postgis_url)
    command.upgrade(cfg, "head")
    return postgis_url


@pytest_asyncio.fixture
async def db_engine(migrated_postgis_url: str) -> AsyncGenerator[AsyncEngine, None]:
    settings = Settings(database_url=migrated_postgis_url, db_pool_size=2, db_max_overflow=2)
    engine = create_async_db_engine(settings)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine: AsyncEngine) -> AsyncGenerator[AsyncSession, None]:
    """Provide an isolated session rolled back after each test."""
    async with db_engine.connect() as connection:
        transaction = await connection.begin()
        session_factory: async_sessionmaker[AsyncSession] = create_session_factory(db_engine)
        async with session_factory(bind=connection) as session:
            yield session
        await transaction.rollback()
