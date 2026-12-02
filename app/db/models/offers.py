from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import TimestampModel


class DiscountOffer(TimestampModel):
    __tablename__ = "discount_offers"

    institute_id: Mapped[UUID] = mapped_column(ForeignKey("institutes.id"), index=True)
    campaign_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("institute_campaigns.id"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    sponsor: Mapped[str] = mapped_column(String(120))
    discount_type: Mapped[str] = mapped_column(String(30))
    discount_value: Mapped[int] = mapped_column(Integer)
    minimum_attendees: Mapped[int] = mapped_column(Integer, default=1)
    maximum_contribution: Mapped[int | None] = mapped_column(Integer)
    eligible_expenses: Mapped[str] = mapped_column(String(200), default="all")
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    terms: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="draft")

    __table_args__ = (
        CheckConstraint(
            "discount_type in ('percentage', 'fixed_amount', 'per_person')",
            name="valid_discount_type",
        ),
        CheckConstraint(
            "status in ('draft', 'approved', 'rejected', 'redeemed')",
            name="valid_offer_status",
        ),
        CheckConstraint("ends_at > starts_at", name="valid_offer_range"),
    )
