from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampModel


class Institute(TimestampModel):
    __tablename__ = "institutes"

    name: Mapped[str] = mapped_column(String(200))
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata")

    users: Mapped[list["User"]] = relationship(back_populates="institute")


class User(TimestampModel):
    __tablename__ = "users"

    institute_id: Mapped[UUID] = mapped_column(ForeignKey("institutes.id"), index=True)
    whatsapp_user_id: Mapped[str | None] = mapped_column(String(128), unique=True)
    phone_e164: Mapped[str | None] = mapped_column(String(20), index=True)
    display_name: Mapped[str | None] = mapped_column(String(150))
    account_status: Mapped[str] = mapped_column(String(30), default="active")
    role: Mapped[str] = mapped_column(String(30), default="alumni")
    preferred_timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    institute: Mapped["Institute"] = relationship(back_populates="users")
    profile: Mapped["AlumniProfile"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    consents: Mapped[list["ConsentRecord"]] = relationship(back_populates="user")
    profile_facts: Mapped[list["ProfileFact"]] = relationship(back_populates="user")
    conversation_state: Mapped["ConversationState | None"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint(
            "account_status in ('active', 'paused', 'blocked', 'deletion_pending')",
            name="valid_account_status",
        ),
        CheckConstraint(
            "role in ('alumni', 'host', 'volunteer', 'institute_admin', 'platform_admin')",
            name="valid_role",
        ),
    )


class AlumniProfile(Base):
    __tablename__ = "alumni_profiles"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    graduation_year: Mapped[int | None] = mapped_column(Integer)
    batch_label: Mapped[str | None] = mapped_column(String(80))
    department: Mapped[str | None] = mapped_column(String(120))
    current_city: Mapped[str | None] = mapped_column(String(120))
    verification_status: Mapped[str] = mapped_column(String(30), default="unverified")
    is_discoverable: Mapped[bool] = mapped_column(default=False)
    badge_visibility: Mapped[str] = mapped_column(String(20), default="private")
    volunteer_opt_in: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    user: Mapped["User"] = relationship(back_populates="profile")

    __table_args__ = (
        CheckConstraint(
            "verification_status in ('unverified', 'pending_review', 'verified', 'rejected')",
            name="valid_verification_status",
        ),
        CheckConstraint(
            "badge_visibility in ('private', 'alumni', 'institute')",
            name="valid_badge_visibility",
        ),
    )


class ProfileFact(TimestampModel):
    __tablename__ = "profile_facts"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    field_name: Mapped[str] = mapped_column(String(80), index=True)
    value_json: Mapped[Any] = mapped_column(JSON)
    source: Mapped[str] = mapped_column(String(40))
    confidence: Mapped[int] = mapped_column(Integer)
    confirmation_status: Mapped[str] = mapped_column(String(30), default="pending")

    user: Mapped["User"] = relationship(back_populates="profile_facts")

    __table_args__ = (
        CheckConstraint("confidence between 0 and 100", name="valid_fact_confidence"),
        CheckConstraint(
            "confirmation_status in ('pending', 'confirmed', 'rejected')",
            name="valid_fact_confirmation",
        ),
    )


class ConsentRecord(TimestampModel):
    __tablename__ = "consent_records"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    purpose: Mapped[str] = mapped_column(String(60), index=True)
    channel: Mapped[str] = mapped_column(String(40))
    consent_version: Mapped[str] = mapped_column(String(30))
    granted: Mapped[bool] = mapped_column()
    source: Mapped[str] = mapped_column(String(40))
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship(back_populates="consents")

    __table_args__ = (
        UniqueConstraint(
            "user_id", "purpose", "channel", "consent_version", name="uq_user_consent"
        ),
    )


class ConversationState(TimestampModel):
    __tablename__ = "conversation_states"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), unique=True)
    state: Mapped[str] = mapped_column(String(40), default="normal")
    state_payload: Mapped[Any] = mapped_column(JSON, default=dict)
    schema_version: Mapped[int] = mapped_column(Integer, default=1)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    user: Mapped["User"] = relationship(back_populates="conversation_state")


class WhatsappWebhookEvent(TimestampModel):
    __tablename__ = "whatsapp_webhook_events"

    provider_event_id: Mapped[str] = mapped_column(String(128), unique=True)
    payload_json: Mapped[Any] = mapped_column(JSON)
    processing_status: Mapped[str] = mapped_column(String(30), default="received")
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_text: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint(
            "processing_status in ('received', 'processing', 'processed', 'failed')",
            name="valid_webhook_status",
        ),
    )
