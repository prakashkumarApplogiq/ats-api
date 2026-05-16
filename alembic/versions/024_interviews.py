"""024 – create tbl_interviews

Revision ID: 024_interviews
Revises: 023_settings_pipeline_stages
Create Date: 2026-04-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "024_interviews"
down_revision = "023_settings_pipeline_stages"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tbl_interviews",
        sa.Column("fld_id", sa.Uuid(), primary_key=True),
        sa.Column("fld_job_id", sa.Uuid(), sa.ForeignKey("tbl_jobs.fld_id", ondelete="SET NULL"), nullable=True),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id", ondelete="SET NULL"), nullable=True),
        sa.Column("fld_interviewer_name", sa.String(150), nullable=True),
        sa.Column("fld_scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fld_duration_minutes", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("fld_interview_type", sa.String(50), nullable=True),
        sa.Column("fld_mode", sa.String(50), nullable=True),
        sa.Column("fld_status", sa.String(50), nullable=True, server_default="Scheduled"),
        sa.Column("fld_notes", sa.Text(), nullable=True),
        sa.Column("fld_feedback", sa.Text(), nullable=True),
        sa.Column("fld_created_by", sa.Uuid(), sa.ForeignKey("tbl_users.fld_id", ondelete="SET NULL"), nullable=True),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )


def downgrade() -> None:
    op.drop_table("tbl_interviews")
