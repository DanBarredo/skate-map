"""Central registry of all SQLAlchemy models for Alembic metadata discovery."""

from app.modules.auth.models import RefreshToken
from app.modules.favourites.models import Favourite
from app.modules.photos.models import PhotoStatus, SpotPhoto
from app.modules.reports.models import ReportReason, ReportStatus, SpotReport
from app.modules.spots.models import Spot, SpotStatus, SpotType, SpotVisibility
from app.modules.users.models import User, UserRole

__all__ = [
    "Favourite",
    "PhotoStatus",
    "RefreshToken",
    "ReportReason",
    "ReportStatus",
    "Spot",
    "SpotPhoto",
    "SpotReport",
    "SpotStatus",
    "SpotType",
    "SpotVisibility",
    "User",
    "UserRole",
]
