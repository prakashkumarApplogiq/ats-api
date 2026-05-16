"""025 – create tbl_tasks

Revision ID: 025_tasks
Revises: 024_interviews
Create Date: 2026-04-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "025_tasks"
down_revision = "024_interviews"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tbl_tasks",
        sa.Column("fld_id", sa.Uuid(), primary_key=True),
        sa.Column("fld_title", sa.String(200), nullable=False),
        sa.Column("fld_description", sa.Text(), nullable=True),
        sa.Column("fld_task_type", sa.String(50), nullable=True),
        sa.Column("fld_assigned_to", sa.Uuid(), sa.ForeignKey("tbl_users.fld_id", ondelete="SET NULL"), nullable=True),
        sa.Column("fld_related_job_id", sa.Uuid(), sa.ForeignKey("tbl_jobs.fld_id", ondelete="SET NULL"), nullable=True),
        sa.Column("fld_related_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id", ondelete="SET NULL"), nullable=True),
        sa.Column("fld_due_date", sa.Date(), nullable=True),
        sa.Column("fld_priority", sa.String(50), nullable=True, server_default="Medium"),
        sa.Column("fld_status", sa.String(50), nullable=True, server_default="Pending"),
        sa.Column("fld_approval_required", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("fld_approved_by", sa.Uuid(), sa.ForeignKey("tbl_users.fld_id", ondelete="SET NULL"), nullable=True),
        sa.Column("fld_approval_notes", sa.Text(), nullable=True),
        sa.Column("fld_created_by", sa.Uuid(), sa.ForeignKey("tbl_users.fld_id", ondelete="SET NULL"), nullable=True),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )


def downgrade() -> None:
    op.drop_table("tbl_tasks")
