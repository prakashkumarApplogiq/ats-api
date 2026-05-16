"""026 – add fld_created_by to tbl_interviews (backfill missing column)

Revision ID: 026_add_interview_created_by
Revises: 025_tasks
Create Date: 2026-04-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "026_add_interview_created_by"
down_revision = "025_tasks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add fld_created_by if it doesn't already exist (idempotent guard via try/except)
    try:
        op.add_column(
            "tbl_interviews",
            sa.Column(
                "fld_created_by",
                sa.Uuid(),
                sa.ForeignKey("tbl_users.fld_id", ondelete="SET NULL"),
                nullable=True,
            ),
        )
    except Exception:
        pass  # column already present — nothing to do


def downgrade() -> None:
    op.drop_column("tbl_interviews", "fld_created_by")
