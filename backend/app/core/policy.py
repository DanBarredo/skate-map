"""Central authorisation policy layer (§5, FR-13).

All access decisions live here — never inline permission checks in handlers.
Non-negotiable privacy invariant:
  Private spots are visible ONLY to their owner. There is no moderator or admin
  exception, including on admin endpoints. Non-owners always receive 404, not 403.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from app.core.errors import ForbiddenError, NotFoundError, UnauthorizedError
from app.modules.spots.models import SpotStatus, SpotVisibility
from app.modules.users.models import UserRole


@dataclass(frozen=True, slots=True)
class Actor:
    """Authenticated (or anonymous) caller identity passed into policy checks."""

    user_id: uuid.UUID | None
    role: UserRole | None
    is_active: bool = True

    @property
    def is_authenticated(self) -> bool:
        return self.user_id is not None and self.role is not None

    @property
    def is_moderator(self) -> bool:
        return (
            self.is_authenticated
            and self.is_active
            and self.role in {UserRole.MODERATOR, UserRole.ADMIN}
        )


ANONYMOUS = Actor(user_id=None, role=None, is_active=False)


class SpotLike(Protocol):
    """Structural type for spot records evaluated by policy functions."""

    created_by: uuid.UUID | None
    visibility: SpotVisibility
    status: SpotStatus
    deleted_at: datetime | None


def require_authenticated(actor: Actor) -> uuid.UUID:
    """Ensure the caller is authenticated and active."""
    if not actor.is_authenticated or actor.user_id is None:
        raise UnauthorizedError("Authentication required.")
    if not actor.is_active:
        raise ForbiddenError("Account is inactive.")
    return actor.user_id


def require_moderator(actor: Actor) -> uuid.UUID:
    """Ensure the caller is an active moderator or admin."""
    user_id = require_authenticated(actor)
    if not actor.is_moderator:
        raise ForbiddenError("Moderator permissions required.")
    return user_id


def is_spot_owner(actor: Actor, created_by: uuid.UUID | None) -> bool:
    """Return True iff the active authenticated caller owns the spot."""
    return (
        actor.is_authenticated
        and actor.is_active
        and actor.user_id is not None
        and created_by is not None
        and actor.user_id == created_by
    )


def can_read_spot(actor: Actor, spot: SpotLike) -> bool:
    """Decide whether `actor` may see `spot` without leaking private spots."""
    if spot.deleted_at is not None:
        return False

    if spot.visibility == SpotVisibility.PRIVATE:
        # Strict FR-13 invariant: owner only, never moderators or admins.
        return is_spot_owner(actor, spot.created_by)

    if spot.status == SpotStatus.PUBLISHED:
        return True

    # Hidden or removed public spots are visible only to active moderators/admins.
    return actor.is_moderator


def authorize_spot_read(actor: Actor, spot: SpotLike | None) -> None:
    """Raise 404 when a spot does not exist or is invisible to `actor`."""
    if spot is None or not can_read_spot(actor, spot):
        raise NotFoundError("Spot not found.")


def authorize_spot_create(actor: Actor) -> uuid.UUID:
    """Any active authenticated user may create a spot."""
    return require_authenticated(actor)


def authorize_spot_modify(actor: Actor, spot: SpotLike | None) -> None:
    """Authorise PATCH or soft-DELETE on a spot (owner or moderator for public spots).

    Private spots return 404 to everyone except their owner — including moderators/admins.
    """
    if spot is None or spot.deleted_at is not None:
        raise NotFoundError("Spot not found.")

    if spot.visibility == SpotVisibility.PRIVATE:
        if not is_spot_owner(actor, spot.created_by):
            raise NotFoundError("Spot not found.")
        return

    require_authenticated(actor)
    if is_spot_owner(actor, spot.created_by) or actor.is_moderator:
        return
    raise ForbiddenError("You do not have permission to modify this spot.")


def authorize_spot_favourite(actor: Actor, spot: SpotLike | None) -> uuid.UUID:
    """Authorise favouriting a spot (must be authenticated and allowed to see it)."""
    user_id = require_authenticated(actor)
    if spot is None or not can_read_spot(actor, spot):
        raise NotFoundError("Spot not found.")
    if spot.visibility == SpotVisibility.PUBLIC and spot.status != SpotStatus.PUBLISHED:
        raise NotFoundError("Spot not found.")
    return user_id


def authorize_spot_report(actor: Actor, spot: SpotLike | None) -> uuid.UUID:
    """Authorise reporting a spot (public published spots only; private spots return 404)."""
    user_id = require_authenticated(actor)
    if (
        spot is None
        or spot.deleted_at is not None
        or spot.visibility != SpotVisibility.PUBLIC
        or spot.status != SpotStatus.PUBLISHED
    ):
        raise NotFoundError("Spot not found.")
    return user_id


def authorize_spot_moderate(actor: Actor, spot: SpotLike | None) -> uuid.UUID:
    """Authorise moderator hide/remove/restore actions (never allowed on private spots)."""
    user_id = require_moderator(actor)
    if spot is None or spot.deleted_at is not None or spot.visibility != SpotVisibility.PUBLIC:
        raise NotFoundError("Spot not found.")
    return user_id
