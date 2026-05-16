"""normalize uuid text formatting for sqlite

SQLite stores UUIDs as TEXT in this project. Earlier seed migrations could insert
UUIDs with dashes into some tables, while other code paths stored hex without dashes.
This migration normalizes UUID-like TEXT columns to hex-without-dashes for SQLite.

Revision ID: 007_normalize_sqlite_uuid_text
Revises: 006_create_candidate_module_tables
Create Date: 2026-04-26
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "007_normalize_sqlite_uuid_text"
down_revision = "006_create_candidate_module_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    if getattr(conn.dialect, "name", "") != "sqlite":
        return

    def _norm(table: str, col: str) -> None:
        conn.execute(
            sa.text(
                f"""
                update {table}
                set {col} = replace({col}, '-', '')
                where {col} like '%-%'
                """
            )
        )

    # Roles + users (FKs rely on consistent formatting)
    _norm("tbl_roles_access", "fld_role_id")
    _norm("tbl_users", "fld_id")
    _norm("tbl_users", "fld_role_id")
    _norm("tbl_users", "fld_department_id")
    _norm("tbl_users", "fld_city_id")

    # Login/password history
    _norm("tbl_users_login_history", "fld_login_id")
    _norm("tbl_users_login_history", "fld_userid")
    _norm("tbl_password_history", "fld_history_id")
    _norm("tbl_password_history", "fld_userid")
    _norm("tbl_password_reset_otps", "fld_otp_id")
    _norm("tbl_password_reset_otps", "fld_userid")

    # Candidate module tables (created in 006)
    for t, c in [
        ("tbl_candidates", "fld_id"),
        ("tbl_candidate_skills", "fld_id"),
        ("tbl_candidate_skills", "fld_candidate_id"),
        ("tbl_candidate_experience", "fld_id"),
        ("tbl_candidate_experience", "fld_candidate_id"),
        ("tbl_candidate_education", "fld_id"),
        ("tbl_candidate_education", "fld_candidate_id"),
        ("tbl_candidate_documents", "fld_id"),
        ("tbl_candidate_documents", "fld_candidate_id"),
        ("tbl_candidate_job_mapping", "fld_id"),
        ("tbl_candidate_job_mapping", "fld_candidate_id"),
        ("tbl_candidate_job_mapping", "fld_job_id"),
        ("tbl_interviews", "fld_id"),
        ("tbl_interviews", "fld_candidate_id"),
        ("tbl_interviews", "fld_job_id"),
        ("tbl_candidate_activity", "fld_id"),
        ("tbl_candidate_activity", "fld_candidate_id"),
        ("tbl_candidate_activity", "fld_created_by"),
        ("tbl_candidate_notes", "fld_id"),
        ("tbl_candidate_notes", "fld_candidate_id"),
        ("tbl_candidate_notes", "fld_created_by"),
        ("tbl_candidate_communications", "fld_id"),
        ("tbl_candidate_communications", "fld_candidate_id"),
        ("tbl_candidate_users", "fld_id"),
        ("tbl_candidate_users", "fld_candidate_id"),
    ]:
        try:
            _norm(t, c)
        except Exception:
            # some environments may not have all optional tables
            pass


def downgrade() -> None:
    # no-op: normalization is irreversible
    return

