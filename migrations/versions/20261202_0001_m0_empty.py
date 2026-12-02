"""M0 infrastructure baseline.

Revision ID: 20261202_0001
Revises:
Create Date: 2026-12-02 12:16:21
"""

from collections.abc import Sequence

revision: str = "20261202_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
