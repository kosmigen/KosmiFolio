"""Persist the personal fund watchlist."""

import sqlalchemy as sa
from alembic import op


revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "watchlist_funds",
        sa.Column("code", sa.String(6), primary_key=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("added_at", sa.String(40), nullable=False),
        sa.Column("note", sa.String(300), nullable=False),
        sa.Column("error", sa.String(300), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("watchlist_funds")
