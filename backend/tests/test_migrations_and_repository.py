"""Integration tests against real PostGIS: migrations, constraints, and Spot Repository."""

import uuid
from datetime import UTC, datetime

import pytest
from alembic import command
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.policy import ANONYMOUS, Actor
from app.modules.favourites.models import Favourite
from app.modules.reports.models import ReportReason, ReportStatus, SpotReport
from app.modules.spots.models import Spot, SpotStatus, SpotType, SpotVisibility
from app.modules.spots.repository import (
    get_visible_spot_by_id,
    make_point_geography,
    public_moderatable_spots_predicate,
    visible_spots_predicate,
)
from app.modules.users.models import User, UserRole
from tests.conftest import build_alembic_config

pytestmark = pytest.mark.integration


def test_alembic_downgrade_and_upgrade_from_scratch(migrated_postgis_url: str) -> None:
    """Verify 0001_initial_schema cleanly downgrades to base and upgrades back to head."""
    cfg = build_alembic_config(migrated_postgis_url)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")


@pytest.mark.asyncio
async def test_extensions_and_spec_indexes_exist(db_session: AsyncSession) -> None:
    extensions = set(
        (
            await db_session.execute(
                text(
                    "SELECT extname FROM pg_extension "
                    "WHERE extname IN ('postgis', 'pg_trgm', 'citext')"
                )
            )
        ).scalars()
    )
    assert extensions == {"postgis", "pg_trgm", "citext"}

    indexes = set(
        (
            await db_session.execute(
                text("SELECT indexname FROM pg_indexes WHERE schemaname = 'public'")
            )
        ).scalars()
    )
    expected_indexes = {
        "ix_spots_location",
        "ix_spots_published_active",
        "ix_spots_name_trgm",
        "uq_spot_reports_open_per_user",
        "pk_favourites",
    }
    assert expected_indexes.issubset(indexes)


@pytest.mark.asyncio
async def test_database_constraints_and_account_anonymisation(db_session: AsyncSession) -> None:
    user = User(
        id=uuid.uuid4(),
        email="Skater@Example.com",
        password_hash="argon2id-hash",
        display_name="Alex",
        role=UserRole.USER,
    )
    db_session.add(user)
    await db_session.flush()

    # citext enforces case-insensitive email uniqueness.
    async with db_session.begin_nested():
        db_session.add(
            User(
                id=uuid.uuid4(),
                email="skater@example.com",
                password_hash="argon2id-hash",
                display_name="Alex Dup",
            )
        )
        with pytest.raises(IntegrityError):
            await db_session.flush()

    # Spot coordinates use lng, lat order and pass min-length check.
    spot = Spot(
        id=uuid.uuid4(),
        created_by=user.id,
        name="Southbank Undercroft",
        description="Classic London banks.",
        location=make_point_geography(lng=-0.1167, lat=51.5065),
        spot_type=SpotType.PLAZA,
        features=["bank", "ledge", "stairs"],
        status=SpotStatus.PUBLISHED,
        visibility=SpotVisibility.PUBLIC,
    )
    db_session.add(spot)
    await db_session.flush()

    coords = (
        await db_session.execute(
            select(
                func.ST_X(text("location::geometry")),
                func.ST_Y(text("location::geometry")),
            ).where(Spot.id == spot.id)
        )
    ).one()
    assert coords[0] == pytest.approx(-0.1167, abs=1e-6)
    assert coords[1] == pytest.approx(51.5065, abs=1e-6)

    # Composite PK on favourites rejects duplicate (user_id, spot_id).
    db_session.add(Favourite(user_id=user.id, spot_id=spot.id))
    await db_session.flush()
    async with db_session.begin_nested():
        db_session.add(Favourite(user_id=user.id, spot_id=spot.id))
        with pytest.raises(IntegrityError):
            await db_session.flush()

    # Unique partial index allows only one open report per user per spot.
    report = SpotReport(
        id=uuid.uuid4(),
        spot_id=spot.id,
        reporter_id=user.id,
        reason=ReportReason.INACCURATE,
        details="Wrong pin",
        status=ReportStatus.OPEN,
    )
    db_session.add(report)
    await db_session.flush()
    async with db_session.begin_nested():
        db_session.add(
            SpotReport(
                id=uuid.uuid4(),
                spot_id=spot.id,
                reporter_id=user.id,
                reason=ReportReason.DUPLICATE,
                status=ReportStatus.OPEN,
            )
        )
        with pytest.raises(IntegrityError):
            await db_session.flush()

    # Dismissing the first report allows a new open report.
    report.status = ReportStatus.DISMISSED
    await db_session.flush()
    db_session.add(
        SpotReport(
            id=uuid.uuid4(),
            spot_id=spot.id,
            reporter_id=user.id,
            reason=ReportReason.CLOSED,
            status=ReportStatus.OPEN,
        )
    )
    await db_session.flush()

    # Hard-deleting user anonymises their spot (ON DELETE SET NULL).
    await db_session.delete(user)
    await db_session.flush()
    await db_session.refresh(spot)
    assert spot.created_by is None


@pytest.mark.asyncio
async def test_spot_repository_enforces_privacy_and_status_filters(
    db_session: AsyncSession,
) -> None:
    owner = User(
        id=uuid.uuid4(),
        email="owner@example.com",
        password_hash="hash",
        display_name="Owner",
    )
    other = User(
        id=uuid.uuid4(),
        email="other@example.com",
        password_hash="hash",
        display_name="Other",
    )
    mod = User(
        id=uuid.uuid4(),
        email="mod@example.com",
        password_hash="hash",
        display_name="Mod",
        role=UserRole.MODERATOR,
    )
    db_session.add_all([owner, other, mod])
    await db_session.flush()

    public_spot = Spot(
        id=uuid.uuid4(),
        created_by=owner.id,
        name="Public Plaza",
        location=make_point_geography(-0.12, 51.50),
        spot_type=SpotType.PLAZA,
        visibility=SpotVisibility.PUBLIC,
        status=SpotStatus.PUBLISHED,
    )
    private_spot = Spot(
        id=uuid.uuid4(),
        created_by=owner.id,
        name="Secret Ledge",
        location=make_point_geography(-0.121, 51.501),
        spot_type=SpotType.STREET,
        visibility=SpotVisibility.PRIVATE,
        status=SpotStatus.PUBLISHED,
    )
    hidden_spot = Spot(
        id=uuid.uuid4(),
        created_by=owner.id,
        name="Hidden Spot",
        location=make_point_geography(-0.122, 51.502),
        spot_type=SpotType.DIY,
        visibility=SpotVisibility.PUBLIC,
        status=SpotStatus.HIDDEN,
    )
    deleted_spot = Spot(
        id=uuid.uuid4(),
        created_by=owner.id,
        name="Deleted Spot",
        location=make_point_geography(-0.123, 51.503),
        spot_type=SpotType.OTHER,
        visibility=SpotVisibility.PUBLIC,
        status=SpotStatus.PUBLISHED,
        deleted_at=datetime.now(UTC),
    )
    db_session.add_all([public_spot, private_spot, hidden_spot, deleted_spot])
    await db_session.flush()

    owner_actor = Actor(user_id=owner.id, role=UserRole.USER)
    other_actor = Actor(user_id=other.id, role=UserRole.USER)
    mod_actor = Actor(user_id=mod.id, role=UserRole.MODERATOR)

    # Owner sees public + own private, not hidden or deleted.
    assert await get_visible_spot_by_id(db_session, public_spot.id, owner_actor) is not None
    assert await get_visible_spot_by_id(db_session, private_spot.id, owner_actor) is not None
    assert await get_visible_spot_by_id(db_session, hidden_spot.id, owner_actor) is None
    assert await get_visible_spot_by_id(db_session, deleted_spot.id, owner_actor) is None

    # Anonymous and other users NEVER see private, hidden, or deleted spots.
    for actor in (ANONYMOUS, other_actor):
        assert await get_visible_spot_by_id(db_session, public_spot.id, actor) is not None
        assert await get_visible_spot_by_id(db_session, private_spot.id, actor) is None
        assert await get_visible_spot_by_id(db_session, hidden_spot.id, actor) is None
        assert await get_visible_spot_by_id(db_session, deleted_spot.id, actor) is None

    # Moderator sees public + hidden (when include_moderated=True), NEVER owner's private spot.
    assert await get_visible_spot_by_id(db_session, private_spot.id, mod_actor) is None
    assert (
        await get_visible_spot_by_id(
            db_session,
            private_spot.id,
            mod_actor,
            include_moderated=True,
        )
        is None
    )
    assert (
        await get_visible_spot_by_id(
            db_session,
            hidden_spot.id,
            mod_actor,
            include_moderated=True,
        )
        is not None
    )

    # List query with visible_spots_predicate and public_moderatable_spots_predicate.
    mod_visible_ids = set(
        (
            await db_session.execute(
                select(Spot.id).where(visible_spots_predicate(mod_actor, include_moderated=True))
            )
        ).scalars()
    )
    assert private_spot.id not in mod_visible_ids
    assert deleted_spot.id not in mod_visible_ids
    assert {public_spot.id, hidden_spot.id}.issubset(mod_visible_ids)

    moderatable_ids = set(
        (
            await db_session.execute(select(Spot.id).where(public_moderatable_spots_predicate()))
        ).scalars()
    )
    assert private_spot.id not in moderatable_ids
    assert deleted_spot.id not in moderatable_ids
    assert {public_spot.id, hidden_spot.id}.issubset(moderatable_ids)
