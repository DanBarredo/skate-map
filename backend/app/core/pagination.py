"""Keyset (cursor) pagination utilities — never use OFFSET (§8)."""

import base64
import json
from typing import Any

from pydantic import BaseModel

from app.core.errors import ValidationAppError


class CursorPage[T](BaseModel):
    """Cursor-paginated list response (§8)."""

    items: list[T]
    next_cursor: str | None = None


def encode_cursor(payload: dict[str, Any]) -> str:
    """Encode a keyset pagination cursor payload as opaque URL-safe base64."""
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(cursor: str) -> dict[str, Any]:
    """Decode and validate an opaque keyset pagination cursor."""
    if not cursor or len(cursor) > 512:
        raise ValidationAppError("Invalid pagination cursor.", code="invalid_cursor")

    padding = "=" * (-len(cursor) % 4)
    try:
        raw = base64.urlsafe_b64decode(f"{cursor}{padding}".encode("ascii"))
        parsed = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationAppError("Invalid pagination cursor.", code="invalid_cursor") from exc

    if not isinstance(parsed, dict):
        raise ValidationAppError("Invalid pagination cursor.", code="invalid_cursor")

    return parsed
