"""027 – backfill missing columns in tbl_interviews

Revision ID: 027_backfill_interview_columns
Revises: 026_add_interview_created_by
Create Date: 2026-04-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.exc import ProgrammingError

revision = "027_backfill_interview_columns"
down_revision = "026_add_interview_created_by"
branch_labels = None
depends_on = None


def _add_if_missing(table: str, column: sa.Column) -> None:
    """Add a column only if it doesn't already exist (idempotent)."""
    try:
        op.add_column(table, column)
    except (ProgrammingError, Exception):
        op.execute("ROLLBACK")
        op.execute("BEGIN")


def upgrade() -> None:
    # Use raw SQL with IF NOT EXISTS — cleanest idempotent approach for Postgres
    op.execute("""
        ALTER TABLE tbl_interviews
            ADD COLUMN IF NOT EXISTS fld_interviewer_name  VARCHAR(150),
            ADD COLUMN IF NOT EXISTS fld_duration_minutes  INTEGER NOT NULL DEFAULT 60,
            ADD COLUMN IF NOT EXISTS fld_interview_type    VARCHAR(50),
            ADD COLUMN IF NOT EXISTS fld_mode              VARCHAR(50),
            ADD COLUMN IF NOT EXISTS fld_status            VARCHAR(50) DEFAULT 'Scheduled',
            ADD COLUMN IF NOT EXISTS fld_notes             TEXT,
            ADD COLUMN IF NOT EXISTS fld_feedback          TEXT
    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE tbl_interviews
            DROP COLUMN IF EXISTS fld_interviewer_name,
            DROP COLUMN IF EXISTS fld_duration_minutes,
            DROP COLUMN IF EXISTS fld_interview_type,
            DROP COLUMN IF EXISTS fld_mode,
            DROP COLUMN IF EXISTS fld_status,
            DROP COLUMN IF EXISTS fld_notes,
            DROP COLUMN IF EXISTS fld_feedback
    """)
