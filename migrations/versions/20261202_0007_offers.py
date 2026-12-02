"""Add institute and vendor discount offers."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261202_0007"
down_revision: str | None = "20261202_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "discount_offers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("institute_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("campaign_id", postgresql.UUID(as_uuid=True)),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("sponsor", sa.String(120), nullable=False),
        sa.Column("discount_type", sa.String(30), nullable=False),
        sa.Column("discount_value", sa.Integer(), nullable=False),
        sa.Column("minimum_attendees", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("maximum_contribution", sa.Integer()),
        sa.Column("eligible_expenses", sa.String(200), nullable=False, server_default="all"),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("terms", sa.Text()),
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["institute_id"], ["institutes.id"]),
        sa.ForeignKeyConstraint(["campaign_id"], ["institute_campaigns.id"]),
        sa.CheckConstraint(
            "discount_type in ('percentage', 'fixed_amount', 'per_person')",
            name="valid_discount_type",
        ),
        sa.CheckConstraint(
            "status in ('draft', 'approved', 'rejected', 'redeemed')", name="valid_offer_status"
        ),
        sa.CheckConstraint("ends_at > starts_at", name="valid_offer_range"),
    )


def downgrade() -> None:
    op.drop_table("discount_offers")
