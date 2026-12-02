"""Add identity, consent, profile facts and conversation state.

Revision ID: 20261202_0002
Revises: 20261202_0001
Create Date: 2026-12-02 12:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261202_0002"
down_revision: str | None = "20261202_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "institutes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("timezone", sa.String(64), nullable=False, server_default="Asia/Kolkata"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("institute_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("whatsapp_user_id", sa.String(128), nullable=True),
        sa.Column("phone_e164", sa.String(20), nullable=True),
        sa.Column("display_name", sa.String(150), nullable=True),
        sa.Column("account_status", sa.String(30), nullable=False, server_default="active"),
        sa.Column("role", sa.String(30), nullable=False, server_default="alumni"),
        sa.Column(
            "preferred_timezone", sa.String(64), nullable=False, server_default="Asia/Kolkata"
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["institute_id"], ["institutes.id"]),
        sa.UniqueConstraint("whatsapp_user_id"),
        sa.CheckConstraint(
            "account_status in ('active', 'paused', 'blocked', 'deletion_pending')",
            name="valid_account_status",
        ),
        sa.CheckConstraint(
            "role in ('alumni', 'host', 'volunteer', 'institute_admin', 'platform_admin')",
            name="valid_role",
        ),
    )
    op.create_index("ix_users_institute_id", "users", ["institute_id"])
    op.create_index("ix_users_phone_e164", "users", ["phone_e164"])

    op.create_table(
        "alumni_profiles",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("graduation_year", sa.Integer(), nullable=True),
        sa.Column("batch_label", sa.String(80), nullable=True),
        sa.Column("department", sa.String(120), nullable=True),
        sa.Column("current_city", sa.String(120), nullable=True),
        sa.Column(
            "verification_status", sa.String(30), nullable=False, server_default="unverified"
        ),
        sa.Column("is_discoverable", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("badge_visibility", sa.String(20), nullable=False, server_default="private"),
        sa.Column(
            "volunteer_opt_in", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.CheckConstraint(
            "verification_status in ('unverified', 'pending_review', 'verified', 'rejected')",
            name="valid_verification_status",
        ),
        sa.CheckConstraint(
            "badge_visibility in ('private', 'alumni', 'institute')", name="valid_badge_visibility"
        ),
    )
    op.create_table(
        "profile_facts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("field_name", sa.String(80), nullable=False),
        sa.Column("value_json", postgresql.JSONB(), nullable=False),
        sa.Column("source", sa.String(40), nullable=False),
        sa.Column("confidence", sa.Integer(), nullable=False),
        sa.Column("confirmation_status", sa.String(30), nullable=False, server_default="pending"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.CheckConstraint("confidence between 0 and 100", name="valid_fact_confidence"),
        sa.CheckConstraint(
            "confirmation_status in ('pending', 'confirmed', 'rejected')",
            name="valid_fact_confirmation",
        ),
    )
    op.create_index("ix_profile_facts_user_id", "profile_facts", ["user_id"])
    op.create_index("ix_profile_facts_field_name", "profile_facts", ["field_name"])
    op.create_table(
        "consent_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("purpose", sa.String(60), nullable=False),
        sa.Column("channel", sa.String(40), nullable=False),
        sa.Column("consent_version", sa.String(30), nullable=False),
        sa.Column("granted", sa.Boolean(), nullable=False),
        sa.Column("source", sa.String(40), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.UniqueConstraint(
            "user_id", "purpose", "channel", "consent_version", name="uq_user_consent"
        ),
    )
    op.create_index("ix_consent_records_user_id", "consent_records", ["user_id"])
    op.create_index("ix_consent_records_purpose", "consent_records", ["purpose"])
    op.create_table(
        "conversation_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("state", sa.String(40), nullable=False, server_default="normal"),
        sa.Column(
            "state_payload",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("schema_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.UniqueConstraint("user_id"),
    )
    op.create_table(
        "whatsapp_webhook_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("provider_event_id", sa.String(128), nullable=False),
        sa.Column("payload_json", postgresql.JSONB(), nullable=False),
        sa.Column("processing_status", sa.String(30), nullable=False, server_default="received"),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_text", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("provider_event_id"),
        sa.CheckConstraint(
            "processing_status in ('received', 'processing', 'processed', 'failed')",
            name="valid_webhook_status",
        ),
    )


def downgrade() -> None:
    op.drop_table("whatsapp_webhook_events")
    op.drop_table("conversation_states")
    op.drop_table("consent_records")
    op.drop_table("profile_facts")
    op.drop_table("alumni_profiles")
    op.drop_table("users")
    op.drop_table("institutes")
