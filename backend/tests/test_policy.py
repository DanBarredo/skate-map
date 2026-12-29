"""Exhaustive authorisation-matrix tests for the central policy layer (§5, §10, FR-13).

Targets 100% coverage of app/core/policy.py and locks down the non-negotiable
private-spot invariant: non-owners (including moderators and admins) always get 404.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

import pytest

from app.core.errors import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.policy import (
    ANONYMOUS,
    Actor,
    authorize_spot_create,
    authorize_spot_favourite,
    authorize_spot_moderate,
    authorize_spot_modify,
    authorize_spot_read,
    authorize_spot_report,
    can_read_spot,
    is_spot_owner,
    require_authenticated,
    require_moderator,
)
from app.modules.spots.models import SpotStatus, SpotVisibility
from app.modules.users.models import UserRole


@dataclass
class FakeSpot:
    created_by: uuid.UUID | None
    visibility: SpotVisibility = SpotVisibility.PUBLIC
    status: SpotStatus = SpotStatus.PUBLISHED
    deleted_at: datetime | None = None


OWNER_ID = uuid.uuid4()
OTHER_ID = uuid.uuid4()
MOD_ID = uuid.uuid4()
ADMIN_ID = uuid.uuid4()

OWNER = Actor(user_id=OWNER_ID, role=UserRole.USER, is_active=True)
INACTIVE_OWNER = Actor(user_id=OWNER_ID, role=UserRole.USER, is_active=False)
OTHER_USER = Actor(user_id=OTHER_ID, role=UserRole.USER, is_active=True)
MODERATOR = Actor(user_id=MOD_ID, role=UserRole.MODERATOR, is_active=True)
INACTIVE_MOD = Actor(user_id=MOD_ID, role=UserRole.MODERATOR, is_active=False)
ADMIN = Actor(user_id=ADMIN_ID, role=UserRole.ADMIN, is_active=True)


def test_require_authenticated_checks_auth_and_active() -> None:
    assert require_authenticated(OWNER) == OWNER_ID

    with pytest.raises(UnauthorizedError):
        require_authenticated(ANONYMOUS)

    with pytest.raises(ForbiddenError):
        require_authenticated(INACTIVE_OWNER)


def test_require_moderator_checks_role_and_active() -> None:
    assert require_moderator(MODERATOR) == MOD_ID
    assert require_moderator(ADMIN) == ADMIN_ID

    with pytest.raises(UnauthorizedError):
        require_moderator(ANONYMOUS)

    with pytest.raises(ForbiddenError):
        require_moderator(OWNER)

    with pytest.raises(ForbiddenError):
        require_moderator(INACTIVE_MOD)


def test_is_spot_owner_requires_active_matching_user() -> None:
    assert is_spot_owner(OWNER, OWNER_ID) is True
    assert is_spot_owner(INACTIVE_OWNER, OWNER_ID) is False
    assert is_spot_owner(OTHER_USER, OWNER_ID) is False
    assert is_spot_owner(OWNER, None) is False
    assert is_spot_owner(ANONYMOUS, OWNER_ID) is False


def test_authorize_spot_create() -> None:
    assert authorize_spot_create(OWNER) == OWNER_ID
    with pytest.raises(UnauthorizedError):
        authorize_spot_create(ANONYMOUS)
    with pytest.raises(ForbiddenError):
        authorize_spot_create(INACTIVE_OWNER)


@pytest.mark.parametrize(
    ("actor", "expected"),
    [
        (ANONYMOUS, True),
        (OWNER, True),
        (OTHER_USER, True),
        (MODERATOR, True),
        (ADMIN, True),
    ],
)
def test_read_public_published_spot_allowed_for_everyone(actor: Actor, expected: bool) -> None:
    spot = FakeSpot(created_by=OWNER_ID)
    assert can_read_spot(actor, spot) is expected
    authorize_spot_read(actor, spot)


@pytest.mark.parametrize(
    "actor",
    [ANONYMOUS, OTHER_USER, MODERATOR, ADMIN, INACTIVE_OWNER],
)
def test_read_private_spot_returns_404_for_non_owners_including_mods_and_admins(
    actor: Actor,
) -> None:
    spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PRIVATE)
    assert can_read_spot(actor, spot) is False
    with pytest.raises(NotFoundError):
        authorize_spot_read(actor, spot)


def test_read_private_spot_allowed_only_for_active_owner() -> None:
    spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PRIVATE)
    assert can_read_spot(OWNER, spot) is True
    authorize_spot_read(OWNER, spot)


@pytest.mark.parametrize("status", [SpotStatus.HIDDEN, SpotStatus.REMOVED])
def test_read_moderated_public_spot_only_for_moderators_and_admins(status: SpotStatus) -> None:
    spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PUBLIC, status=status)

    for allowed in (MODERATOR, ADMIN):
        assert can_read_spot(allowed, spot) is True
        authorize_spot_read(allowed, spot)

    for denied in (ANONYMOUS, OWNER, OTHER_USER, INACTIVE_MOD):
        assert can_read_spot(denied, spot) is False
        with pytest.raises(NotFoundError):
            authorize_spot_read(denied, spot)


@pytest.mark.parametrize("actor", [ANONYMOUS, OWNER, OTHER_USER, MODERATOR, ADMIN])
def test_read_soft_deleted_or_missing_spot_returns_404(actor: Actor) -> None:
    deleted = FakeSpot(created_by=OWNER_ID, deleted_at=datetime.now(UTC))
    assert can_read_spot(actor, deleted) is False
    with pytest.raises(NotFoundError):
        authorize_spot_read(actor, deleted)
    with pytest.raises(NotFoundError):
        authorize_spot_read(actor, None)


def test_modify_public_spot_matrix() -> None:
    spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PUBLIC)

    authorize_spot_modify(OWNER, spot)
    authorize_spot_modify(MODERATOR, spot)
    authorize_spot_modify(ADMIN, spot)

    with pytest.raises(UnauthorizedError):
        authorize_spot_modify(ANONYMOUS, spot)

    with pytest.raises(ForbiddenError):
        authorize_spot_modify(OTHER_USER, spot)

    with pytest.raises(ForbiddenError):
        authorize_spot_modify(INACTIVE_OWNER, spot)


@pytest.mark.parametrize("actor", [ANONYMOUS, OTHER_USER, MODERATOR, ADMIN, INACTIVE_OWNER])
def test_modify_private_spot_returns_404_for_non_owners(actor: Actor) -> None:
    spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PRIVATE)
    with pytest.raises(NotFoundError):
        authorize_spot_modify(actor, spot)


def test_modify_private_spot_allowed_for_owner_and_404_for_deleted_or_none() -> None:
    private_spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PRIVATE)
    authorize_spot_modify(OWNER, private_spot)

    deleted_spot = FakeSpot(created_by=OWNER_ID, deleted_at=datetime.now(UTC))
    with pytest.raises(NotFoundError):
        authorize_spot_modify(OWNER, deleted_spot)
    with pytest.raises(NotFoundError):
        authorize_spot_modify(OWNER, None)


def test_favourite_spot_matrix() -> None:
    public_spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PUBLIC)
    private_spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PRIVATE)
    hidden_spot = FakeSpot(
        created_by=OWNER_ID,
        visibility=SpotVisibility.PUBLIC,
        status=SpotStatus.HIDDEN,
    )

    assert authorize_spot_favourite(OTHER_USER, public_spot) == OTHER_ID
    assert authorize_spot_favourite(OWNER, private_spot) == OWNER_ID

    with pytest.raises(UnauthorizedError):
        authorize_spot_favourite(ANONYMOUS, public_spot)

    for actor in (OTHER_USER, MODERATOR, ADMIN):
        with pytest.raises(NotFoundError):
            authorize_spot_favourite(actor, private_spot)

    # Moderators cannot favourite hidden spots either.
    with pytest.raises(NotFoundError):
        authorize_spot_favourite(MODERATOR, hidden_spot)
    with pytest.raises(NotFoundError):
        authorize_spot_favourite(OWNER, None)


def test_report_spot_matrix() -> None:
    public_spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PUBLIC)
    private_spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PRIVATE)
    hidden_spot = FakeSpot(created_by=OWNER_ID, status=SpotStatus.HIDDEN)

    assert authorize_spot_report(OTHER_USER, public_spot) == OTHER_ID
    assert authorize_spot_report(OWNER, public_spot) == OWNER_ID

    with pytest.raises(UnauthorizedError):
        authorize_spot_report(ANONYMOUS, public_spot)

    # Private spots cannot be reported or discovered via report endpoints.
    for actor in (OWNER, OTHER_USER, MODERATOR, ADMIN):
        with pytest.raises(NotFoundError):
            authorize_spot_report(actor, private_spot)

    with pytest.raises(NotFoundError):
        authorize_spot_report(OTHER_USER, hidden_spot)
    with pytest.raises(NotFoundError):
        authorize_spot_report(OTHER_USER, None)


def test_moderate_spot_matrix_enforces_private_spot_404() -> None:
    public_spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PUBLIC)
    private_spot = FakeSpot(created_by=OWNER_ID, visibility=SpotVisibility.PRIVATE)
    deleted_spot = FakeSpot(created_by=OWNER_ID, deleted_at=datetime.now(UTC))

    assert authorize_spot_moderate(MODERATOR, public_spot) == MOD_ID
    assert authorize_spot_moderate(ADMIN, public_spot) == ADMIN_ID

    with pytest.raises(UnauthorizedError):
        authorize_spot_moderate(ANONYMOUS, public_spot)
    with pytest.raises(ForbiddenError):
        authorize_spot_moderate(OWNER, public_spot)

    # Non-negotiable: moderators and admins get 404 on private spots.
    for mod in (MODERATOR, ADMIN):
        with pytest.raises(NotFoundError):
            authorize_spot_moderate(mod, private_spot)
        with pytest.raises(NotFoundError):
            authorize_spot_moderate(mod, deleted_spot)
        with pytest.raises(NotFoundError):
            authorize_spot_moderate(mod, None)
