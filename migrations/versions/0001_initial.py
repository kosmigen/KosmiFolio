"""Create the fund history cache and analysis snapshots."""

import sqlalchemy as sa
from alembic import op


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "fund_history_cache",
        sa.Column("code", sa.String(6), primary_key=True),
        sa.Column("cached_at", sa.Float(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.create_table(
        "analysis_snapshots",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_analysis_snapshots_created_at", "analysis_snapshots", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_analysis_snapshots_created_at", table_name="analysis_snapshots")
    op.drop_table("analysis_snapshots")
    op.drop_table("fund_history_cache")
