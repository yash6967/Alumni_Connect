"""Add regions, locations, travel preferences and availability.

Revision ID: 20261202_0003
Revises: 20261202_0002
Create Date: 2026-12-02 12:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geography
from sqlalchemy.dialects import postgresql

revision: str = "20261202_0003"
down_revision: str | None = "20261202_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.create_table(
        "city_regions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("institute_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("city", sa.String(120), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("boundary", Geography("POLYGON", srid=4326), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["institute_id"], ["institutes.id"]),
    )
    op.create_index("ix_city_regions_institute_id", "city_regions", ["institute_id"])
    op.create_index("ix_city_regions_city", "city_regions", ["city"])
    op.create_table(
        "user_locations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("point", Geography("POINT", srid=4326), nullable=False),
        sa.Column("city", sa.String(120), nullable=False),
        sa.Column("region_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("accuracy_meters", sa.Integer(), nullable=True),
        sa.Column("visibility", sa.String(20), nullable=False, server_default="matching_only"),
        sa.Column(
            "shared_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["region_id"], ["city_regions.id"]),
        sa.CheckConstraint(
            "source in ('gps', 'selected_area', 'city')", name="valid_location_source"
        ),
        sa.CheckConstraint(
            "visibility in ('matching_only', 'approximate_area', 'hidden')",
            name="valid_location_visibility",
        ),
    )
    op.create_index("ix_user_locations_user_id", "user_locations", ["user_id"])
    op.create_index("ix_user_locations_region_id", "user_locations", ["region_id"])
    op.create_index("ix_user_locations_expires_at", "user_locations", ["expires_at"])
    op.create_table(
        "user_travel_preferences",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("travel_mode", sa.String(20), nullable=False, server_default="drive"),
        sa.Column("max_travel_minutes", sa.Integer(), nullable=False, server_default="15"),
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
            "travel_mode in ('drive', 'walk', 'cycle', 'transit')", name="valid_travel_mode"
        ),
        sa.CheckConstraint("max_travel_minutes between 1 and 180", name="valid_travel_limit"),
    )
    op.create_table(
        "availability_windows",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(20), nullable=False, server_default="manual"),
        sa.Column("visibility", sa.String(20), nullable=False, server_default="matching_only"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.CheckConstraint("ends_at > starts_at", name="valid_availability_range"),
        sa.CheckConstraint(
            "source in ('manual', 'admin_assisted')", name="valid_availability_source"
        ),
        sa.CheckConstraint(
            "visibility in ('matching_only', 'hidden')", name="valid_availability_visibility"
        ),
    )
    op.create_index("ix_availability_windows_user_id", "availability_windows", ["user_id"])
    op.create_index("ix_availability_windows_starts_at", "availability_windows", ["starts_at"])
    op.create_index("ix_availability_windows_ends_at", "availability_windows", ["ends_at"])


def downgrade() -> None:
    op.drop_table("availability_windows")
    op.drop_table("user_travel_preferences")
    op.drop_table("user_locations")
    op.drop_table("city_regions")
