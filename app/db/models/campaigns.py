from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import TimestampModel


class InstituteCampaign(TimestampModel):
    __tablename__ = "institute_campaigns"

    institute_id: Mapped[UUID] = mapped_column(ForeignKey("institutes.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    objective: Mapped[str | None] = mapped_column(String(200))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    target_city: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(30), default="draft")
    target_participant_count: Mapped[int | None] = mapped_column(Integer)

    __table_args__ = (
        CheckConstraint(
            "status in ('draft', 'active', 'completed', 'cancelled')",
            name="valid_campaign_status",
        ),
        CheckConstraint("ends_at > starts_at", name="valid_campaign_range"),
    )


class CampaignRegion(TimestampModel):
    __tablename__ = "campaign_regions"

    campaign_id: Mapped[UUID] = mapped_column(
        ForeignKey("institute_campaigns.id"), primary_key=True
    )
    region_id: Mapped[UUID] = mapped_column(ForeignKey("city_regions.id"), primary_key=True)
    participant_target: Mapped[int] = mapped_column(Integer, default=0)


class CampaignVolunteer(TimestampModel):
    __tablename__ = "campaign_volunteers"

    campaign_id: Mapped[UUID] = mapped_column(
        ForeignKey("institute_campaigns.id"), primary_key=True
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(60), default="volunteer")
    status: Mapped[str] = mapped_column(String(30), default="invited")

    __table_args__ = (
        CheckConstraint(
            "status in ('invited', 'accepted', 'declined', 'completed')",
            name="valid_campaign_volunteer_status",
        ),
    )
