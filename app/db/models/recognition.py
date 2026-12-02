from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampModel


class ContributionEvent(TimestampModel):
    __tablename__ = "contribution_events"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    meetup_id: Mapped[UUID | None] = mapped_column(ForeignKey("meetups.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(50), index=True)
    points: Mapped[int] = mapped_column(Integer, default=0)
    evidence: Mapped[dict[str, object]] = mapped_column(JSON, default=dict)


class BadgeDefinition(TimestampModel):
    __tablename__ = "badge_definitions"

    code: Mapped[str] = mapped_column(String(60), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text)
    rule_json: Mapped[dict[str, object]] = mapped_column(JSON)
    active: Mapped[bool] = mapped_column(default=True)


class UserBadge(Base):
    __tablename__ = "user_badges"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    badge_id: Mapped[UUID] = mapped_column(ForeignKey("badge_definitions.id"), primary_key=True)
    awarded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    visible: Mapped[bool] = mapped_column(default=False)


class ConnectionMission(TimestampModel):
    __tablename__ = "connection_missions"

    requester_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    recipient_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="pending_requester")
    prompt: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint(
            "status in ('pending_requester', 'pending_recipient', 'accepted', "
            "'declined', 'dismissed', 'expired')",
            name="valid_connection_mission_status",
        ),
    )
