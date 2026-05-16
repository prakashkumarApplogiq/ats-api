"""create candidate module tables (tbl_candidates + related)

Revision ID: 006_create_candidate_module_tables
Revises: 005_seed_profile_pictures
Create Date: 2026-04-26
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "006_create_candidate_module_tables"
down_revision = "005_seed_profile_pictures"
branch_labels = None
depends_on = None


def _drop_table_if_exists(name: str) -> None:
    """
    Use DROP TABLE IF EXISTS to avoid aborting transactions (notably on Postgres).
    """
    conn = op.get_bind()
    dialect = getattr(conn.dialect, "name", "")
    if dialect == "postgresql":
        op.execute(sa.text(f'DROP TABLE IF EXISTS "{name}" CASCADE'))
    else:
        op.execute(sa.text(f'DROP TABLE IF EXISTS "{name}"'))


def upgrade() -> None:
    # Remove legacy prototype tables if they exist
    _drop_table_if_exists("resumes")
    _drop_table_if_exists("candidates")

    # 5.1 tbl_candidates
    op.create_table(
        "tbl_candidates",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_first_name", sa.String(length=100), nullable=True),
        sa.Column("fld_last_name", sa.String(length=100), nullable=True),
        sa.Column("fld_email", sa.String(length=150), nullable=True),
        sa.Column("fld_phone", sa.String(length=20), nullable=True),
        sa.Column("fld_alternate_phone", sa.String(length=20), nullable=True),
        sa.Column("fld_linkedin_url", sa.Text(), nullable=True),
        sa.Column("fld_github_url", sa.Text(), nullable=True),
        sa.Column("fld_total_experience", sa.Numeric(10, 2), nullable=True),
        sa.Column("fld_current_company", sa.String(length=150), nullable=True),
        sa.Column("fld_current_designation", sa.String(length=150), nullable=True),
        sa.Column("fld_current_ctc", sa.Numeric(10, 2), nullable=True),
        sa.Column("fld_expected_ctc", sa.Numeric(10, 2), nullable=True),
        sa.Column("fld_notice_period", sa.Integer(), nullable=True),
        sa.Column("fld_current_location", sa.String(length=150), nullable=True),
        sa.Column("fld_preferred_location", sa.String(length=150), nullable=True),
        sa.Column("fld_work_authorization", sa.String(length=100), nullable=True),
        sa.Column("fld_summary", sa.Text(), nullable=True),
        sa.Column("fld_status", sa.String(length=50), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5.2 tbl_candidate_skills
    op.create_table(
        "tbl_candidate_skills",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=False),
        sa.Column("fld_skill_name", sa.String(length=100), nullable=True),
        sa.Column("fld_experience_years", sa.Numeric(10, 2), nullable=True),
        sa.Column("fld_proficiency", sa.String(length=50), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5.3 tbl_candidate_experience
    op.create_table(
        "tbl_candidate_experience",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=False),
        sa.Column("fld_company_name", sa.String(length=150), nullable=True),
        sa.Column("fld_designation", sa.String(length=150), nullable=True),
        sa.Column("fld_start_date", sa.Date(), nullable=True),
        sa.Column("fld_end_date", sa.Date(), nullable=True),
        sa.Column("fld_responsibilities", sa.Text(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5.4 tbl_candidate_education
    op.create_table(
        "tbl_candidate_education",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=False),
        sa.Column("fld_degree", sa.String(length=150), nullable=True),
        sa.Column("fld_institution", sa.String(length=150), nullable=True),
        sa.Column("fld_year_of_passing", sa.Integer(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5.5 tbl_candidate_documents
    op.create_table(
        "tbl_candidate_documents",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=False),
        sa.Column("fld_document_type", sa.String(length=50), nullable=True),
        sa.Column("fld_file_url", sa.Text(), nullable=True),
        sa.Column("fld_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5.6 tbl_candidate_job_mapping
    op.create_table(
        "tbl_candidate_job_mapping",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=False),
        sa.Column("fld_job_id", sa.Uuid(), nullable=True),
        sa.Column("fld_status", sa.String(length=50), nullable=True),
        sa.Column("fld_source", sa.String(length=100), nullable=True),
        sa.Column("fld_submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5.7 tbl_interviews
    op.create_table(
        "tbl_interviews",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=False),
        sa.Column("fld_job_id", sa.Uuid(), nullable=True),
        sa.Column("fld_round", sa.Integer(), nullable=True),
        sa.Column("fld_interviewer_name", sa.String(length=150), nullable=True),
        sa.Column("fld_scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fld_status", sa.String(length=50), nullable=True),
        sa.Column("fld_feedback", sa.Text(), nullable=True),
        sa.Column("fld_rating", sa.Integer(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5.8 tbl_candidate_activity
    op.create_table(
        "tbl_candidate_activity",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=False),
        sa.Column("fld_action", sa.String(length=100), nullable=True),
        sa.Column("fld_description", sa.Text(), nullable=True),
        sa.Column("fld_created_by", sa.Uuid(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5.9 tbl_candidate_notes
    op.create_table(
        "tbl_candidate_notes",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=False),
        sa.Column("fld_note", sa.Text(), nullable=True),
        sa.Column("fld_created_by", sa.Uuid(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5.10 tbl_candidate_communications
    op.create_table(
        "tbl_candidate_communications",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=False),
        sa.Column("fld_type", sa.String(length=50), nullable=True),
        sa.Column("fld_subject", sa.String(length=200), nullable=True),
        sa.Column("fld_message", sa.Text(), nullable=True),
        sa.Column("fld_status", sa.String(length=50), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5.11 tbl_candidate_users (optional)
    op.create_table(
        "tbl_candidate_users",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=False),
        sa.Column("fld_email", sa.String(length=150), nullable=True),
        sa.Column("fld_password_hash", sa.Text(), nullable=True),
        sa.Column("fld_last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # Indexes from the plan
    op.create_index("idx_candidates_email", "tbl_candidates", ["fld_email"])
    op.create_index("idx_candidates_phone", "tbl_candidates", ["fld_phone"])
    op.create_index("idx_job_mapping_job", "tbl_candidate_job_mapping", ["fld_job_id"])
    op.create_index("idx_job_mapping_status", "tbl_candidate_job_mapping", ["fld_status"])


def downgrade() -> None:
    for idx in [
        "idx_job_mapping_status",
        "idx_job_mapping_job",
        "idx_candidates_phone",
        "idx_candidates_email",
    ]:
        try:
            op.drop_index(idx)
        except Exception:
            pass

    for t in [
        "tbl_candidate_users",
        "tbl_candidate_communications",
        "tbl_candidate_notes",
        "tbl_candidate_activity",
        "tbl_interviews",
        "tbl_candidate_job_mapping",
        "tbl_candidate_documents",
        "tbl_candidate_education",
        "tbl_candidate_experience",
        "tbl_candidate_skills",
        "tbl_candidates",
    ]:
        _drop_table_if_exists(t)

