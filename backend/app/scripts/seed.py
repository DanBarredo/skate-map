"""Seed 1,000 synthetic Greater London skate spots for spatial benchmarks (§1.3, §15)."""

import asyncio
import random
import uuid

import structlog
from pwdlib import PasswordHash
from sqlalchemy import func, select

from app.core.logging import configure_logging
from app.database import dispose_engine, get_session_factory
from app.modules.spots.models import Spot, SpotStatus, SpotType, SpotVisibility
from app.modules.spots.repository import make_point_geography
from app.modules.users.models import User, UserRole

SEED_TARGET_SPOTS = 1_000
SEED_USER_EMAIL = "seed-contributor@skatemap.local"

# Greater London bounding box (lng, lat order)
LONDON_MIN_LNG, LONDON_MAX_LNG = -0.489, 0.236
LONDON_MIN_LAT, LONDON_MAX_LAT = 51.286, 51.692

AREAS = (
    "Southbank",
    "Hackney",
    "Shoreditch",
    "Camden",
    "Brixton",
    "Stratford",
    "Peckham",
    "Bethnal Green",
    "Clapham",
    "Greenwich",
    "Islington",
    "Victoria Park",
    "Mile End",
    "Wembley",
    "Battersea",
    "Dalston",
)

SPOT_NOUNS = (
    "Ledge",
    "Plaza",
    "Stairs",
    "Banks",
    "Bowl",
    "Flatbar",
    "Manual Pad",
    "Courtyard",
    "Underpass",
    "Skatepark",
    "Gap",
    "DIY",
)

FEATURE_POOL = (
    "ledge",
    "rail",
    "stairs",
    "gap",
    "manual_pad",
    "transition",
    "bank",
    "curb",
    "flatground",
    "bowl",
)


async def seed_database(target_count: int = SEED_TARGET_SPOTS) -> int:
    """Idempotently seed `target_count` synthetic public skate spots."""
    logger = structlog.get_logger("app.seed")
    session_factory = get_session_factory()
    rng = random.Random(42)
    pwd_hasher = PasswordHash.recommended()

    async with session_factory() as session:
        existing_count = (await session.execute(select(func.count(Spot.id)))).scalar_one()
        if existing_count >= target_count:
            logger.info("seed_skipped", existing_spots=existing_count, target=target_count)
            return 0

        seed_user = (
            await session.execute(select(User).where(User.email == SEED_USER_EMAIL))
        ).scalar_one_or_none()
        if seed_user is None:
            seed_user = User(
                id=uuid.uuid5(uuid.NAMESPACE_DNS, SEED_USER_EMAIL),
                email=SEED_USER_EMAIL,
                password_hash=pwd_hasher.hash("seed-only-not-for-prod-login"),
                display_name="London Seed Contributor",
                role=UserRole.USER,
                is_active=True,
            )
            session.add(seed_user)
            await session.flush()

        to_create = target_count - existing_count
        spot_types = list(SpotType)

        for index in range(existing_count, existing_count + to_create):
            lng = rng.uniform(LONDON_MIN_LNG, LONDON_MAX_LNG)
            lat = rng.uniform(LONDON_MIN_LAT, LONDON_MAX_LAT)
            area = rng.choice(AREAS)
            noun = rng.choice(SPOT_NOUNS)
            spot_type = rng.choice(spot_types)
            features = sorted(rng.sample(FEATURE_POOL, k=rng.randint(1, 4)))

            session.add(
                Spot(
                    id=uuid.uuid4(),
                    created_by=seed_user.id,
                    name=f"{area} {noun} #{index + 1}",
                    description=f"Synthetic {spot_type.value} spot in {area} for spatial testing.",
                    location=make_point_geography(lng=lng, lat=lat),
                    spot_type=spot_type,
                    features=features,
                    status=SpotStatus.PUBLISHED,
                    visibility=SpotVisibility.PUBLIC,
                )
            )

        await session.commit()
        logger.info("seed_completed", created_spots=to_create, total_spots=target_count)
        return to_create


async def _main() -> None:
    configure_logging()
    try:
        await seed_database()
    finally:
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(_main())
