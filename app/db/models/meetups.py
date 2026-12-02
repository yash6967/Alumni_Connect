from datetime import UTC, datetime
from uuid import UUID

from geoalchemy2 import Geography
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampModel


class Interest(TimestampModel):
    __tablename__ = "interests"

    name: Mapped[str] = mapped_column(String(120), unique=True)
    normalized_name: Mapped[str] = mapped_column(String(120), unique=True, index=True)


class UserInterest(TimestampModel):
    __tablename__ = "user_interests"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    interest_id: Mapped[UUID] = mapped_column(ForeignKey("interests.id"), index=True)
    strength: Mapped[int] = mapped_column(Integer, default=100)

    __table_args__ = (
        CheckConstraint("strength between 1 and 100", name="valid_interest_strength"),
    )


class Meetup(TimestampModel):
    __tablename__ = "meetups"

    institute_id: Mapped[UUID] = mapped_column(ForeignKey("institutes.id"), index=True)
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(180))
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="draft")
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    venue_name: Mapped[str | None] = mapped_column(String(200))
    venue_point = mapped_column(Geography("POINT", srid=4326), nullable=True)
    venue_address_private: Mapped[str | None] = mapped_column(Text)
    target_city: Mapped[str | None] = mapped_column(String(120))
    target_region_id: Mapped[UUID | None] = mapped_column(ForeignKey("city_regions.id"))
    travel_mode: Mapped[str] = mapped_column(String(20), default="drive")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    __table_args__ = (
        CheckConstraint(
            "status in ('draft', 'proposed', 'confirmed', 'completed', 'cancelled')",
            name="valid_meetup_status",
        ),
    )


class MeetupParticipant(Base):
    __tablename__ = "meetup_participants"

    meetup_id: Mapped[UUID] = mapped_column(ForeignKey("meetups.id"), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    invitation_status: Mapped[str] = mapped_column(String(20), default="suggested")
    attendance_status: Mapped[str] = mapped_column(String(20), default="unknown")
    participant_role: Mapped[str] = mapped_column(String(20), default="attendee")
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint(
            "invitation_status in ('suggested', 'invited', 'accepted', 'declined', 'withdrawn')",
            name="valid_invitation_status",
        ),
        CheckConstraint(
            "attendance_status in ('unknown', 'attended', 'no_show', 'excused')",
            name="valid_attendance_status",
        ),
    )
