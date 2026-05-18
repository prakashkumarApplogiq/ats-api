"""create tbl_user_preferences

Revision ID: 045_create_user_preferences
Revises: 044_create_notifications
Create Date: 2026-05-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "045_create_user_preferences"
down_revision = "044_create_notifications"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tbl_user_preferences",
        sa.Column("fld_id", sa.Uuid(), nullable=False),
        sa.Column("fld_userid", sa.Uuid(), nullable=False),
        sa.Column("fld_theme", sa.String(length=20), nullable=False, server_default="system"),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["fld_userid"], ["tbl_users.fld_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("fld_id"),
        sa.UniqueConstraint("fld_userid", name="uq_tbl_user_preferences_userid"),
    )
    op.create_index("ix_tbl_user_preferences_fld_userid", "tbl_user_preferences", ["fld_userid"])


def downgrade() -> None:
    op.drop_index("ix_tbl_user_preferences_fld_userid", table_name="tbl_user_preferences")
    op.drop_table("tbl_user_preferences")
