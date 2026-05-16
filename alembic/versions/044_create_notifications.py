"""create tbl_notifications

Revision ID: 044_create_notifications
Revises: 043_fix_requisition_fld_days_open_nullable
Create Date: 2026-05-07
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "044_create_notifications"
down_revision = "043_fix_requisition_fld_days_open_nullable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tbl_notifications",
        sa.Column("fld_id", sa.Uuid(), nullable=False),
        sa.Column("fld_user_id", sa.Uuid(), nullable=False),
        sa.Column("fld_type", sa.String(length=40), nullable=False),
        sa.Column("fld_title", sa.String(length=200), nullable=False),
        sa.Column("fld_message", sa.Text(), nullable=True),
        sa.Column("fld_entity", sa.String(length=40), nullable=True),
        sa.Column("fld_entity_id", sa.String(length=64), nullable=True),
        sa.Column("fld_link", sa.String(length=255), nullable=True),
        sa.Column("fld_is_read", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("fld_read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["fld_user_id"], ["tbl_users.fld_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("fld_id"),
    )
    op.create_index("ix_tbl_notifications_user_read", "tbl_notifications", ["fld_user_id", "fld_is_read"])
    op.create_index("ix_tbl_notifications_user_created", "tbl_notifications", ["fld_user_id", "fld_created_at"])


def downgrade() -> None:
    op.drop_index("ix_tbl_notifications_user_created", table_name="tbl_notifications")
    op.drop_index("ix_tbl_notifications_user_read", table_name="tbl_notifications")
    op.drop_table("tbl_notifications")
