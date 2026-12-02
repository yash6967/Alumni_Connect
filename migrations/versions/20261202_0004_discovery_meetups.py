"""Add interests, discovery relationships and meetup lifecycle.

Revision ID: 20261202_0004
Revises: 20261202_0003
Create Date: 2026-12-02 12:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geography
from sqlalchemy.dialects import postgresql

revision: str = "20261202_0004"
down_revision: str | None = "20261202_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "interests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("normalized_name", sa.String(120), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("name"),
        sa.UniqueConstraint("normalized_name"),
    )
    op.create_index("ix_interests_normalized_name", "interests", ["normalized_name"])
    op.create_table(
        "user_interests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("interest_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("strength", sa.Integer(), nullable=False, server_default="100"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["interest_id"], ["interests.id"]),
        sa.CheckConstraint("strength between 1 and 100", name="valid_interest_strength"),
    )
    op.create_index("ix_user_interests_user_id", "user_interests", ["user_id"])
    op.create_index("ix_user_interests_interest_id", "user_interests", ["interest_id"])
    op.create_table(
        "meetups",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("institute_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("venue_name", sa.String(200), nullable=True),
        sa.Column("venue_point", Geography("POINT", srid=4326), nullable=True),
        sa.Column("venue_address_private", sa.Text(), nullable=True),
        sa.Column("target_city", sa.String(120), nullable=True),
        sa.Column("target_region_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("travel_mode", sa.String(20), nullable=False, server_default="drive"),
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
        sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
        sa.ForeignKeyConstraint(["target_region_id"], ["city_regions.id"]),
        sa.CheckConstraint(
            "status in ('draft', 'proposed', 'confirmed', 'completed', 'cancelled')",
            name="valid_meetup_status",
        ),
    )
    op.create_index("ix_meetups_institute_id", "meetups", ["institute_id"])
    op.create_index("ix_meetups_created_by", "meetups", ["created_by"])
    op.create_table(
        "meetup_participants",
        sa.Column("meetup_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("invitation_status", sa.String(20), nullable=False, server_default="suggested"),
        sa.Column("attendance_status", sa.String(20), nullable=False, server_default="unknown"),
        sa.Column("participant_role", sa.String(20), nullable=False, server_default="attendee"),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["meetup_id"], ["meetups.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.CheckConstraint(
            "invitation_status in ('suggested', 'invited', 'accepted', 'declined', 'withdrawn')",
            name="valid_invitation_status",
        ),
        sa.CheckConstraint(
            "attendance_status in ('unknown', 'attended', 'no_show', 'excused')",
            name="valid_attendance_status",
        ),
    )


def downgrade() -> None:
    op.drop_table("meetup_participants")
    op.drop_table("meetups")
    op.drop_table("user_interests")
    op.drop_table("interests")
