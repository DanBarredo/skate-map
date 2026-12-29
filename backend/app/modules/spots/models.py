"""Spot model and enums with PostGIS geography(Point, 4326) (§7)."""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from geoalchemy2 import Geography
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, func, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SpotType(StrEnum):
    STREET = "street"
    PARK = "park"
    PLAZA = "plaza"
    BOWL = "bowl"
    DIY = "diy"
    OTHER = "other"


class SpotStatus(StrEnum):
    PUBLISHED = "published"
    HIDDEN = "hidden"
    REMOVED = "removed"


class SpotVisibility(StrEnum):
    PUBLIC = "public"
    PRIVATE = "private"


spot_type_enum = PG_ENUM(
    SpotType,
    name="spot_type",
    values_callable=lambda enum_cls: [member.value for member in enum_cls],
    create_type=True,
)
spot_status_enum = PG_ENUM(
    SpotStatus,
    name="spot_status",
    values_callable=lambda enum_cls: [member.value for member in enum_cls],
    create_type=True,
)
spot_visibility_enum = PG_ENUM(
    SpotVisibility,
    name="spot_visibility",
    values_callable=lambda enum_cls: [member.value for member in enum_cls],
    create_type=True,
)


class Spot(Base):
    """Skate spot stored with PostGIS geography(Point, 4326) (§7)."""

    __tablename__ = "spots"
    __table_args__ = (
        CheckConstraint("char_length(name) >= 3", name="name_min_length"),
        CheckConstraint(
            "description IS NULL OR char_length(description) <= 1000",
            name="description_max_length",
        ),
        Index("ix_spots_location", "location", postgresql_using="gist"),
        Index(
            "ix_spots_published_active",
            "status",
            postgresql_where=text("status = 'published' AND deleted_at IS NULL"),
        ),
        Index(
            "ix_spots_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
        Index("ix_spots_created_by", "created_by"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Coordinates are always built via ST_MakePoint(lng, lat) with SRID 4326.
    location: Mapped[Any] = mapped_column(
        Geography(geometry_type="POINT", srid=4326, spatial_index=False),
        nullable=False,
    )
    spot_type: Mapped[SpotType] = mapped_column(spot_type_enum, nullable=False)
    features: Mapped[list[str]] = mapped_column(
        ARRAY(Text),
        nullable=False,
        default=list,
        server_default=text("'{}'::text[]"),
    )
    status: Mapped[SpotStatus] = mapped_column(
        spot_status_enum,
        nullable=False,
        default=SpotStatus.PUBLISHED,
        server_default=SpotStatus.PUBLISHED.value,
    )
    visibility: Mapped[SpotVisibility] = mapped_column(
        spot_visibility_enum,
        nullable=False,
        default=SpotVisibility.PUBLIC,
        server_default=SpotVisibility.PUBLIC.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
