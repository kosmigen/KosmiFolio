"""Keep screening results separate from comparison snapshots."""

import sqlalchemy as sa
from alembic import op


revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "screening_snapshots",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_screening_snapshots_created_at", "screening_snapshots", ["created_at"])


def downgrade() -> None:
    op.drop_table("screening_snapshots")
