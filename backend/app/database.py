"""Async SQLAlchemy 2.0 database engine, session factory, and declarative base."""

from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import UserDefinedType

from app.config import Settings, get_settings

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Declarative base shared by all SkateMap SQLAlchemy models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class CIText(UserDefinedType[str]):
    """PostgreSQL case-insensitive text (`citext`) column type."""

    cache_ok = True

    def get_col_spec(self, **kw: Any) -> str:
        return "CITEXT"


def create_async_db_engine(
    settings: Settings | None = None, *, url: str | None = None
) -> AsyncEngine:
    """Create an async SQLAlchemy engine configured for local PostGIS or Neon."""
    cfg = settings or get_settings()
    target_url = url or cfg.database_url

    # Neon's PgBouncer pooler in transaction mode does not preserve asyncpg
    # prepared statements across connections; disable statement caching when configured.
    connect_args: dict[str, Any] = {}
    if not cfg.db_prepared_statements:
        connect_args["statement_cache_size"] = 0

    return create_async_engine(
        target_url,
        echo=cfg.debug,
        pool_size=cfg.db_pool_size,
        max_overflow=cfg.db_max_overflow,
        pool_timeout=cfg.db_pool_timeout_seconds,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create an async session factory bound to the given engine."""
    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


_default_engine: AsyncEngine | None = None
_default_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    """Lazily initialize the process-wide async engine."""
    global _default_engine
    if _default_engine is None:
        _default_engine = create_async_db_engine()
    return _default_engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Lazily initialize the process-wide async session factory."""
    global _default_session_factory
    if _default_session_factory is None:
        _default_session_factory = create_session_factory(get_engine())
    return _default_session_factory


async def dispose_engine() -> None:
    """Dispose the process-wide engine during graceful shutdown."""
    global _default_engine, _default_session_factory
    if _default_engine is not None:
        await _default_engine.dispose()
        _default_engine = None
        _default_session_factory = None


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding an async database session."""
    session_factory = get_session_factory()
    async with session_factory() as session:
        yield session
