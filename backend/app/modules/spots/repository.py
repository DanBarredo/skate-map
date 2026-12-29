"""Central Spot Repository (§5, FR-13).

All spot reads MUST go through this repository so visibility, status, and
soft-delete filters are enforced consistently in one place.
"""

import uuid
from typing import Any

from geoalchemy2 import Geography
from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.policy import Actor
from app.modules.spots.models import Spot, SpotStatus, SpotVisibility


def make_point_geography(lng: float, lat: float) -> ColumnElement[Any]:
    """Build a PostGIS geography(Point, 4326) with strictly `lng, lat` order."""
    return func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326).cast(Geography)


def visible_spots_predicate(
    actor: Actor,
    *,
    include_moderated: bool = False,
) -> ColumnElement[bool]:
    """Return the canonical SQL predicate for spots visible to `actor`.

    Enforces:
      - Soft-deleted spots (`deleted_at IS NOT NULL`) are always excluded.
      - Private spots are visible ONLY to their owner (`created_by = actor.user_id`),
        never to moderators or admins, even when `include_moderated=True`.
      - Non-published public spots are visible only when `include_moderated=True`
        and `actor.is_moderator`.
    """
    not_deleted = Spot.deleted_at.is_(None)

    if include_moderated and actor.is_moderator:
        public_clause: ColumnElement[bool] = Spot.visibility == SpotVisibility.PUBLIC
    else:
        public_clause = and_(
            Spot.visibility == SpotVisibility.PUBLIC,
            Spot.status == SpotStatus.PUBLISHED,
        )

    if actor.is_authenticated and actor.is_active and actor.user_id is not None:
        own_private_clause = and_(
            Spot.visibility == SpotVisibility.PRIVATE,
            Spot.created_by == actor.user_id,
        )
        return and_(not_deleted, or_(public_clause, own_private_clause))

    return and_(not_deleted, public_clause)


def public_moderatable_spots_predicate() -> ColumnElement[bool]:
    """Predicate for admin/moderation queries: strictly public, non-deleted spots only."""
    return and_(
        Spot.deleted_at.is_(None),
        Spot.visibility == SpotVisibility.PUBLIC,
    )


async def get_visible_spot_by_id(
    session: AsyncSession,
    spot_id: uuid.UUID,
    actor: Actor,
    *,
    include_moderated: bool = False,
) -> Spot | None:
    """Fetch a single spot by ID if and only if it is visible to `actor`."""
    stmt = select(Spot).where(
        Spot.id == spot_id,
        visible_spots_predicate(actor, include_moderated=include_moderated),
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
