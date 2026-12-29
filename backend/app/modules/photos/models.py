"""Spot photo model for Phase 1 uploads and Phase 2 AI tagging (§7)."""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

MAX_PHOTO_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB (§5)


class PhotoStatus(StrEnum):
    PENDING_UPLOAD = "pending_upload"
    UPLOADED = "uploaded"
    APPROVED = "approved"
    REJECTED = "rejected"


photo_status_enum = PG_ENUM(
    PhotoStatus,
    name="photo_status",
    values_callable=lambda enum_cls: [member.value for member in enum_cls],
    create_type=True,
)


class SpotPhoto(Base):
    """Photo attached to a skate spot stored in Cloud Storage (§7)."""

    __tablename__ = "spot_photos"
    __table_args__ = (
        CheckConstraint(
            f"size_bytes > 0 AND size_bytes <= {MAX_PHOTO_SIZE_BYTES}",
            name="size_bytes_bounds",
        ),
        Index("ix_spot_photos_spot_id", "spot_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    spot_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("spots.id", ondelete="CASCADE"),
        nullable=False,
    )
    uploader_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    storage_key: Mapped[str] = mapped_column(String(512), unique=True, nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[PhotoStatus] = mapped_column(
        photo_status_enum,
        nullable=False,
        default=PhotoStatus.PENDING_UPLOAD,
        server_default=PhotoStatus.PENDING_UPLOAD.value,
    )
    ai_tags: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
