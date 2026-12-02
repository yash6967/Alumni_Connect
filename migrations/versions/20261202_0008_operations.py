"""Add notification delivery audit records."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261202_0008"
down_revision: str | None = "20261202_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "notification_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("channel", sa.String(40), nullable=False, server_default="whatsapp"),
        sa.Column("provider_message_id", sa.String(128)),
        sa.Column("template_name", sa.String(120)),
        sa.Column("reason", sa.String(120)),
        sa.Column("status", sa.String(30), nullable=False, server_default="queued"),
        sa.Column("error_code", sa.String(100)),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
    )
    op.create_index("ix_notification_logs_user_id", "notification_logs", ["user_id"])
    op.create_index(
        "ix_notification_logs_provider_message_id",
        "notification_logs",
        ["provider_message_id"],
    )


def downgrade() -> None:
    op.drop_table("notification_logs")
