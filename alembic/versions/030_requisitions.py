"""create tbl_requisitions

Revision ID: 030
Revises: 029
Create Date: 2026-04-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "030"
down_revision = "029"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("""
        CREATE TABLE IF NOT EXISTS tbl_requisitions (
            fld_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            fld_req_code VARCHAR(20) UNIQUE NOT NULL,
            fld_job_title VARCHAR(200) NOT NULL,
            fld_company_id UUID REFERENCES tbl_companies(fld_id) ON DELETE SET NULL,
            fld_industry VARCHAR(100),
            fld_location VARCHAR(200),
            fld_employment_type VARCHAR(50),
            fld_work_mode VARCHAR(50),
            fld_no_of_openings INTEGER NOT NULL DEFAULT 1,
            fld_priority VARCHAR(20) NOT NULL DEFAULT 'Medium',
            fld_status VARCHAR(30) NOT NULL DEFAULT 'Draft',
            fld_raised_by UUID REFERENCES tbl_users(fld_id) ON DELETE SET NULL,
            fld_approved_by UUID REFERENCES tbl_users(fld_id) ON DELETE SET NULL,
            fld_approval_notes TEXT,
            fld_is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
            fld_created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            fld_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """))


def downgrade() -> None:
    op.drop_table("tbl_requisitions")
