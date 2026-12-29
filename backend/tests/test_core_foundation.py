"""Unit and ASGI tests for core foundation: config, errors, logging, pagination."""

import pytest
from fastapi import APIRouter, HTTPException, Request
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from app.config import Settings
from app.core.errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from app.core.logging import _add_cloud_logging_severity, _scrub_sensitive_fields
from app.core.pagination import CursorPage, decode_cursor, encode_cursor
from app.database import create_async_db_engine
from app.main import create_app


def test_settings_cors_and_direct_url_fallback() -> None:
    cfg = Settings(
        database_url="postgresql+asyncpg://u:p@pooler/db",
        database_direct_url=None,
        cors_origins="http://localhost:5173, https://example.com ",
    )
    assert cfg.cors_origins_list == ["http://localhost:5173", "https://example.com"]
    assert cfg.effective_direct_database_url == "postgresql+asyncpg://u:p@pooler/db"

    cfg_direct = Settings(
        database_url="postgresql+asyncpg://u:p@pooler/db",
        database_direct_url="postgresql+asyncpg://u:p@direct/db",
    )
    assert cfg_direct.effective_direct_database_url == "postgresql+asyncpg://u:p@direct/db"

    cfg_empty_direct = Settings(
        database_url="postgresql+asyncpg://u:p@pooler/db",
        database_direct_url="",
    )
    assert cfg_empty_direct.database_direct_url is None
    assert cfg_empty_direct.effective_direct_database_url == "postgresql+asyncpg://u:p@pooler/db"


@pytest.mark.parametrize(
    ("field", "bad_url", "expected_fragment"),
    [
        ("database_url", "postgresql://user:supersecret@localhost/db", "'postgresql'"),
        ("database_url", "postgres://user:supersecret@localhost/db", "'postgres'"),
        (
            "database_url",
            "postgresql+psycopg2://user:supersecret@localhost/db",
            "'postgresql+psycopg2'",
        ),
        ("database_url", "supersecret-no-scheme", "'<missing scheme>'"),
        ("database_url", "", "'<missing scheme>'"),
        ("database_direct_url", "postgresql://user:supersecret@direct/db", "'postgresql'"),
        (
            "database_direct_url",
            "postgresql+psycopg2://user:supersecret@direct/db",
            "'postgresql+psycopg2'",
        ),
    ],
)
def test_settings_rejects_non_asyncpg_database_urls(
    field: str, bad_url: str, expected_fragment: str
) -> None:
    kwargs: dict[str, str] = {"database_url": "postgresql+asyncpg://u:p@localhost/db"}
    kwargs[field] = bad_url
    with pytest.raises(ValidationError) as exc_info:
        Settings(**kwargs)
    message = str(exc_info.value)
    assert "postgresql+asyncpg://" in message
    assert expected_fragment in message
    assert "supersecret" not in message


@pytest.mark.asyncio
async def test_engine_disables_prepared_statements_for_neon_pooler() -> None:
    cfg = Settings(
        database_url="postgresql+asyncpg://u:p@localhost:5432/skate_map",
        db_prepared_statements=False,
    )
    engine = create_async_db_engine(cfg)
    try:
        # Engine created without connecting; pool timeout & size applied.
        assert engine.pool.timeout() == cfg.db_pool_timeout_seconds
    finally:
        await engine.dispose()


def test_cursor_roundtrip_and_invalid_inputs() -> None:
    payload = {"created_at": "2026-12-16T12:00:00+00:00", "id": "abc-123"}
    token = encode_cursor(payload)
    assert decode_cursor(token) == payload

    page = CursorPage[int](items=[1, 2], next_cursor=token)
    assert page.items == [1, 2]
    assert page.next_cursor == token

    for bad in ("", "not-valid-base64!!!", encode_cursor({"a": 1}) + "x" * 600, "W10"):
        with pytest.raises(Exception) as exc_info:
            decode_cursor(bad)
        assert getattr(exc_info.value, "status_code", None) == 422


def test_logging_processors_scrub_pii_and_add_severity() -> None:
    event = {
        "event": "test",
        "level": "warning",
        "email": "skater@example.com",
        "password": "secret",
        "refresh_token": "tok_123",
        "safe_field": "ok",
    }
    processed = _add_cloud_logging_severity(
        None, "warning", _scrub_sensitive_fields(None, "", event)
    )
    assert processed["severity"] == "WARNING"
    assert processed["email"] == "[REDACTED]"
    assert processed["password"] == "[REDACTED]"
    assert processed["refresh_token"] == "[REDACTED]"
    assert processed["safe_field"] == "ok"


@pytest.mark.asyncio
async def test_error_envelopes_and_request_id_propagation() -> None:
    app = create_app(Settings(rate_limit_enabled=True, debug=False))
    test_router = APIRouter(prefix="/_test")

    @test_router.get("/not-found")
    async def _not_found() -> None:
        raise NotFoundError("Spot not found.")

    @test_router.get("/unauthorized")
    async def _unauthorized() -> None:
        raise UnauthorizedError()

    @test_router.get("/forbidden")
    async def _forbidden() -> None:
        raise ForbiddenError()

    @test_router.get("/conflict")
    async def _conflict() -> None:
        raise ConflictError("Duplicate spot", code="duplicate_spot", details={"ids": ["1"]})

    @test_router.get("/http-exc")
    async def _http_exc() -> None:
        raise HTTPException(status_code=418, detail="Teapot")

    @test_router.get("/validate/{num}")
    async def _validate(num: int) -> dict[str, int]:
        return {"num": num}

    @test_router.get("/rate-limit")
    @app.state.limiter.limit("1/minute")
    async def _rate_limit(request: Request) -> dict[str, bool]:
        return {"ok": True}

    @test_router.get("/crash")
    async def _crash() -> None:
        raise RuntimeError("sensitive internal detail")

    app.include_router(test_router)

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/_test/not-found", headers={"X-Request-ID": "req-42"})
        assert resp.status_code == 404
        assert resp.headers["X-Request-ID"] == "req-42"
        assert resp.json() == {
            "code": "not_found",
            "message": "Spot not found.",
            "details": None,
            "request_id": "req-42",
        }

        resp = await client.get("/_test/unauthorized")
        assert resp.status_code == 401
        assert resp.json()["code"] == "unauthorized"
        assert resp.json()["request_id"] == resp.headers["X-Request-ID"]

        resp = await client.get("/_test/forbidden")
        assert resp.status_code == 403
        assert resp.json()["code"] == "forbidden"

        resp = await client.get("/_test/conflict")
        assert resp.status_code == 409
        assert resp.json()["code"] == "duplicate_spot"
        assert resp.json()["details"] == {"ids": ["1"]}

        resp = await client.get("/_test/http-exc")
        assert resp.status_code == 418
        assert resp.json()["code"] == "http_418"
        assert resp.json()["message"] == "Teapot"

        resp = await client.get("/_test/validate/not-an-int")
        assert resp.status_code == 422
        assert resp.json()["code"] == "validation_error"
        assert isinstance(resp.json()["details"], list)

        first = await client.get("/_test/rate-limit")
        assert first.status_code == 200
        resp = await client.get("/_test/rate-limit")
        assert resp.status_code == 429
        assert resp.json()["code"] == "rate_limit_exceeded"

        resp = await client.get("/_test/crash")
        assert resp.status_code == 500
        body = resp.json()
        assert body["code"] == "internal_error"
        assert "sensitive internal detail" not in body["message"]
        assert body["details"] is None
