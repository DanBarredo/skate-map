"""Spot report model with unique partial index for one open report per user per spot (§7)."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Text, func, text
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ReportReason(StrEnum):
    INACCURATE = "inaccurate"
    DANGEROUS = "dangerous"
    INAPPROPRIATE = "inappropriate"
    DUPLICATE = "duplicate"
    CLOSED = "closed"
    OTHER = "other"


class ReportStatus(StrEnum):
    OPEN = "open"
    ACTIONED = "actioned"
    DISMISSED = "dismissed"


report_reason_enum = PG_ENUM(
    ReportReason,
    name="report_reason",
    values_callable=lambda enum_cls: [member.value for member in enum_cls],
    create_type=True,
)
report_status_enum = PG_ENUM(
    ReportStatus,
    name="report_status",
    values_callable=lambda enum_cls: [member.value for member in enum_cls],
    create_type=True,
)


class SpotReport(Base):
    """User-submitted moderation report on a public spot (§7)."""

    __tablename__ = "spot_reports"
    __table_args__ = (
        CheckConstraint(
            "details IS NULL OR char_length(details) <= 1000",
            name="details_max_length",
        ),
        Index("ix_spot_reports_spot_id", "spot_id"),
        Index(
            "uq_spot_reports_open_per_user",
            "spot_id",
            "reporter_id",
            unique=True,
            postgresql_where=text("status = 'open'"),
        ),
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
    reporter_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reason: Mapped[ReportReason] = mapped_column(report_reason_enum, nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ReportStatus] = mapped_column(
        report_status_enum,
        nullable=False,
        default=ReportStatus.OPEN,
        server_default=ReportStatus.OPEN.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
