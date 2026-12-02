from datetime import UTC, datetime
from uuid import UUID

from geoalchemy2 import Geography
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampModel


class CityRegion(TimestampModel):
    __tablename__ = "city_regions"

    institute_id: Mapped[UUID] = mapped_column(ForeignKey("institutes.id"), index=True)
    city: Mapped[str] = mapped_column(String(120), index=True)
    name: Mapped[str] = mapped_column(String(120))
    boundary = mapped_column(Geography(geometry_type="POLYGON", srid=4326, nullable=True))


class UserLocation(TimestampModel):
    __tablename__ = "user_locations"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    point = mapped_column(
        Geography(geometry_type="POINT", srid=4326),
        nullable=False,
    )
    city: Mapped[str] = mapped_column(String(120))
    region_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("city_regions.id"),
        index=True,
        nullable=True,
    )
    source: Mapped[str] = mapped_column(String(30))
    accuracy_meters: Mapped[int | None] = mapped_column(Integer)
    visibility: Mapped[str] = mapped_column(String(20), default="matching_only")
    shared_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    __table_args__ = (
        CheckConstraint(
            "source in ('gps', 'selected_area', 'city')",
            name="valid_location_source",
        ),
        CheckConstraint(
            "visibility in ('matching_only', 'approximate_area', 'hidden')",
            name="valid_location_visibility",
        ),
    )


class UserTravelPreference(Base):
    __tablename__ = "user_travel_preferences"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id"),
        primary_key=True,
    )
    travel_mode: Mapped[str] = mapped_column(String(20), default="drive")
    max_travel_minutes: Mapped[int] = mapped_column(Integer, default=15)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    __table_args__ = (
        CheckConstraint(
            "travel_mode in ('drive', 'walk', 'cycle', 'transit')",
            name="valid_travel_mode",
        ),
        CheckConstraint(
            "max_travel_minutes between 1 and 180",
            name="valid_travel_limit",
        ),
    )


class AvailabilityWindow(TimestampModel):
    __tablename__ = "availability_windows"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    source: Mapped[str] = mapped_column(String(20), default="manual")
    visibility: Mapped[str] = mapped_column(String(20), default="matching_only")

    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="valid_availability_range"),
        CheckConstraint(
            "source in ('manual', 'admin_assisted')",
            name="valid_availability_source",
        ),
        CheckConstraint(
            "visibility in ('matching_only', 'hidden')",
            name="valid_availability_visibility",
        ),
    )
