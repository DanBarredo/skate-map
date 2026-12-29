"""Initial SkateMap schema with PostGIS, pg_trgm, and citext (§7).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-16 12:20:00+00:00
"""

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.database import CIText

revision: str = "0001_initial_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


user_role_enum = postgresql.ENUM(
    "user",
    "moderator",
    "admin",
    name="user_role",
    create_type=False,
)
spot_type_enum = postgresql.ENUM(
    "street",
    "park",
    "plaza",
    "bowl",
    "diy",
    "other",
    name="spot_type",
    create_type=False,
)
spot_status_enum = postgresql.ENUM(
    "published",
    "hidden",
    "removed",
    name="spot_status",
    create_type=False,
)
spot_visibility_enum = postgresql.ENUM(
    "public",
    "private",
    name="spot_visibility",
    create_type=False,
)
photo_status_enum = postgresql.ENUM(
    "pending_upload",
    "uploaded",
    "approved",
    "rejected",
    name="photo_status",
    create_type=False,
)
report_reason_enum = postgresql.ENUM(
    "inaccurate",
    "dangerous",
    "inappropriate",
    "duplicate",
    "closed",
    "other",
    name="report_reason",
    create_type=False,
)
report_status_enum = postgresql.ENUM(
    "open",
    "actioned",
    "dismissed",
    name="report_status",
    create_type=False,
)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE EXTENSION IF NOT EXISTS citext")

    bind = op.get_bind()
    user_role_enum.create(bind, checkfirst=True)
    spot_type_enum.create(bind, checkfirst=True)
    spot_status_enum.create(bind, checkfirst=True)
    spot_visibility_enum.create(bind, checkfirst=True)
    photo_status_enum.create(bind, checkfirst=True)
    report_reason_enum.create(bind, checkfirst=True)
    report_status_enum.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", CIText(), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=80), nullable=False),
        sa.Column("role", user_role_enum, server_default="user", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )

    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replaced_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["replaced_by"],
            ["refresh_tokens.id"],
            name=op.f("fk_refresh_tokens_replaced_by_refresh_tokens"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_refresh_tokens_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_refresh_tokens")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_refresh_tokens_token_hash")),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"], unique=False)

    op.create_table(
        "spots",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "location",
            geoalchemy2.types.Geography(
                geometry_type="POINT",
                srid=4326,
                from_text="ST_GeogFromText",
                name="geography",
                spatial_index=False,
            ),
            nullable=False,
        ),
        sa.Column("spot_type", spot_type_enum, nullable=False),
        sa.Column(
            "features",
            postgresql.ARRAY(sa.Text()),
            server_default=sa.text("'{}'::text[]"),
            nullable=False,
        ),
        sa.Column("status", spot_status_enum, server_default="published", nullable=False),
        sa.Column("visibility", spot_visibility_enum, server_default="public", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("char_length(name) >= 3", name=op.f("ck_spots_name_min_length")),
        sa.CheckConstraint(
            "description IS NULL OR char_length(description) <= 1000",
            name=op.f("ck_spots_description_max_length"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            name=op.f("fk_spots_created_by_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_spots")),
    )
    op.create_index("ix_spots_created_by", "spots", ["created_by"], unique=False)
    op.create_index(
        "ix_spots_location",
        "spots",
        ["location"],
        unique=False,
        postgresql_using="gist",
    )
    op.create_index(
        "ix_spots_name_trgm",
        "spots",
        ["name"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"name": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_spots_published_active",
        "spots",
        ["status"],
        unique=False,
        postgresql_where=sa.text("status = 'published' AND deleted_at IS NULL"),
    )

    op.create_table(
        "favourites",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("spot_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["spot_id"],
            ["spots.id"],
            name=op.f("fk_favourites_spot_id_spots"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_favourites_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "spot_id", name=op.f("pk_favourites")),
    )

    op.create_table(
        "spot_photos",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("spot_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("uploader_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("status", photo_status_enum, server_default="pending_upload", nullable=False),
        sa.Column("ai_tags", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "size_bytes > 0 AND size_bytes <= 5242880",
            name=op.f("ck_spot_photos_size_bytes_bounds"),
        ),
        sa.ForeignKeyConstraint(
            ["spot_id"],
            ["spots.id"],
            name=op.f("fk_spot_photos_spot_id_spots"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["uploader_id"],
            ["users.id"],
            name=op.f("fk_spot_photos_uploader_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_spot_photos")),
        sa.UniqueConstraint("storage_key", name=op.f("uq_spot_photos_storage_key")),
    )
    op.create_index("ix_spot_photos_spot_id", "spot_photos", ["spot_id"], unique=False)

    op.create_table(
        "spot_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("spot_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reporter_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reason", report_reason_enum, nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("status", report_status_enum, server_default="open", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("resolved_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.CheckConstraint(
            "details IS NULL OR char_length(details) <= 1000",
            name=op.f("ck_spot_reports_details_max_length"),
        ),
        sa.ForeignKeyConstraint(
            ["reporter_id"],
            ["users.id"],
            name=op.f("fk_spot_reports_reporter_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by"],
            ["users.id"],
            name=op.f("fk_spot_reports_resolved_by_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["spot_id"],
            ["spots.id"],
            name=op.f("fk_spot_reports_spot_id_spots"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_spot_reports")),
    )
    op.create_index("ix_spot_reports_spot_id", "spot_reports", ["spot_id"], unique=False)
    op.create_index(
        "uq_spot_reports_open_per_user",
        "spot_reports",
        ["spot_id", "reporter_id"],
        unique=True,
        postgresql_where=sa.text("status = 'open'"),
    )


def downgrade() -> None:
    op.drop_index("uq_spot_reports_open_per_user", table_name="spot_reports")
    op.drop_index("ix_spot_reports_spot_id", table_name="spot_reports")
    op.drop_table("spot_reports")

    op.drop_index("ix_spot_photos_spot_id", table_name="spot_photos")
    op.drop_table("spot_photos")

    op.drop_table("favourites")

    op.drop_index("ix_spots_published_active", table_name="spots")
    op.drop_index("ix_spots_name_trgm", table_name="spots")
    op.drop_index("ix_spots_location", table_name="spots")
    op.drop_index("ix_spots_created_by", table_name="spots")
    op.drop_table("spots")

    op.drop_index("ix_refresh_tokens_user_id", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")

    op.drop_table("users")

    bind = op.get_bind()
    report_status_enum.drop(bind, checkfirst=True)
    report_reason_enum.drop(bind, checkfirst=True)
    photo_status_enum.drop(bind, checkfirst=True)
    spot_visibility_enum.drop(bind, checkfirst=True)
    spot_status_enum.drop(bind, checkfirst=True)
    spot_type_enum.drop(bind, checkfirst=True)
    user_role_enum.drop(bind, checkfirst=True)
