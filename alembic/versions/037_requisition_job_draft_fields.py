"""requisition columns for job-parity draft and created job link

Revision ID: 037_requisition_job_draft
Revises: 036_add_interview_result
Create Date: 2026-05-06
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "037_requisition_job_draft"
down_revision = "036_add_interview_result"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    cols = [
        ("fld_job_description", "TEXT"),
        ("fld_required_skills", "TEXT"),
        ("fld_preferred_skills", "TEXT"),
        ("fld_experience_min", "DOUBLE PRECISION"),
        ("fld_experience_max", "DOUBLE PRECISION"),
        ("fld_ctc_min", "NUMERIC(10, 2)"),
        ("fld_ctc_max", "NUMERIC(10, 2)"),
        ("fld_open_date", "DATE"),
        ("fld_close_date", "DATE"),
        ("fld_account_manager_id", "UUID"),
        ("fld_interview_levels", "TEXT"),
        ("fld_draft_notes_json", "TEXT"),
        ("fld_draft_docs_json", "TEXT"),
        ("fld_created_job_id", "UUID"),
    ]
    for name, typ in cols:
        conn.execute(sa.text(f"ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS {name} {typ}"))

    conn.execute(
        sa.text(
            """
            DO $$
            BEGIN
              IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'fk_tbl_requisitions_account_manager'
              ) THEN
                ALTER TABLE tbl_requisitions
                ADD CONSTRAINT fk_tbl_requisitions_account_manager
                FOREIGN KEY (fld_account_manager_id) REFERENCES tbl_users(fld_id) ON DELETE SET NULL;
              END IF;
            END $$;
            """
        )
    )
    conn.execute(
        sa.text(
            """
            DO $$
            BEGIN
              IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'fk_tbl_requisitions_created_job'
              ) THEN
                ALTER TABLE tbl_requisitions
                ADD CONSTRAINT fk_tbl_requisitions_created_job
                FOREIGN KEY (fld_created_job_id) REFERENCES tbl_jobs(fld_id) ON DELETE SET NULL;
              END IF;
            END $$;
            """
        )
    )
    conn.execute(
        sa.text(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_tbl_requisitions_fld_created_job_id ON tbl_requisitions (fld_created_job_id) WHERE fld_created_job_id IS NOT NULL"
        )
    )


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("DROP INDEX IF EXISTS uq_tbl_requisitions_fld_created_job_id"))
    for stmt in [
        "ALTER TABLE tbl_requisitions DROP CONSTRAINT IF EXISTS fk_tbl_requisitions_created_job",
        "ALTER TABLE tbl_requisitions DROP CONSTRAINT IF EXISTS fk_tbl_requisitions_account_manager",
    ]:
        conn.execute(sa.text(stmt))
    for name in [
        "fld_created_job_id",
        "fld_draft_docs_json",
        "fld_draft_notes_json",
        "fld_interview_levels",
        "fld_account_manager_id",
        "fld_close_date",
        "fld_open_date",
        "fld_ctc_max",
        "fld_ctc_min",
        "fld_experience_max",
        "fld_experience_min",
        "fld_preferred_skills",
        "fld_required_skills",
        "fld_job_description",
    ]:
        conn.execute(sa.text(f"ALTER TABLE tbl_requisitions DROP COLUMN IF EXISTS {name}"))
