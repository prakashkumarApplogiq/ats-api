"""reconcile requisitions schema with new module

Revision ID: 031
Revises: 030
Create Date: 2026-04-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "031"
down_revision = "030"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()

    # If table doesn't exist, nothing to reconcile (030 will create it).
    exists = conn.execute(
        sa.text(
            """
            SELECT EXISTS (
              SELECT 1
              FROM information_schema.tables
              WHERE table_schema = 'public' AND table_name = 'tbl_requisitions'
            )
            """
        )
    ).scalar()
    if not exists:
        return

    # Add new-schema columns idempotently.
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_req_code VARCHAR(20)"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_job_title VARCHAR(200)"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_company_id UUID"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_industry VARCHAR(100)"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_location VARCHAR(200)"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_employment_type VARCHAR(50)"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_work_mode VARCHAR(50)"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_no_of_openings INTEGER"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_raised_by UUID"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_approved_by UUID"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_approval_notes TEXT"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ADD COLUMN IF NOT EXISTS fld_updated_at TIMESTAMPTZ"))

    # Backfill from legacy columns when present.
    conn.execute(sa.text("UPDATE tbl_requisitions SET fld_req_code = COALESCE(fld_req_code, fld_code)"))
    conn.execute(sa.text("UPDATE tbl_requisitions SET fld_job_title = COALESCE(fld_job_title, fld_role)"))
    conn.execute(sa.text("UPDATE tbl_requisitions SET fld_industry = COALESCE(fld_industry, fld_dept)"))

    # Best-effort company name -> company id mapping for legacy data.
    conn.execute(
        sa.text(
            """
            UPDATE tbl_requisitions r
            SET fld_company_id = c.fld_id
            FROM tbl_companies c
            WHERE r.fld_company_id IS NULL
              AND (
                lower(coalesce(r.fld_company, '')) = lower(coalesce(c.fld_company_name, ''))
                OR lower(coalesce(r.fld_company, '')) = lower(coalesce(c.fld_display_name, ''))
              )
            """
        )
    )

    # Fill required defaults.
    conn.execute(sa.text("UPDATE tbl_requisitions SET fld_req_code = COALESCE(fld_req_code, 'REQ-' || upper(substr(replace(fld_id::text, '-', ''), 1, 8)))"))
    conn.execute(sa.text("UPDATE tbl_requisitions SET fld_job_title = COALESCE(fld_job_title, 'Untitled Requisition')"))
    conn.execute(sa.text("UPDATE tbl_requisitions SET fld_no_of_openings = COALESCE(fld_no_of_openings, 1)"))
    conn.execute(sa.text("UPDATE tbl_requisitions SET fld_updated_at = COALESCE(fld_updated_at, fld_created_at, NOW())"))
    conn.execute(sa.text("UPDATE tbl_requisitions SET fld_status = COALESCE(fld_status, 'Draft')"))
    conn.execute(sa.text("UPDATE tbl_requisitions SET fld_priority = COALESCE(fld_priority, 'Medium')"))
    conn.execute(sa.text("UPDATE tbl_requisitions SET fld_is_deleted = COALESCE(fld_is_deleted, FALSE)"))

    # Add FK constraints safely if they don't exist yet.
    conn.execute(
        sa.text(
            """
            DO $$
            BEGIN
              IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                WHERE conname = 'fk_tbl_requisitions_company_id'
              ) THEN
                ALTER TABLE tbl_requisitions
                ADD CONSTRAINT fk_tbl_requisitions_company_id
                FOREIGN KEY (fld_company_id) REFERENCES tbl_companies(fld_id) ON DELETE SET NULL;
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
                SELECT 1 FROM pg_constraint
                WHERE conname = 'fk_tbl_requisitions_raised_by'
              ) THEN
                ALTER TABLE tbl_requisitions
                ADD CONSTRAINT fk_tbl_requisitions_raised_by
                FOREIGN KEY (fld_raised_by) REFERENCES tbl_users(fld_id) ON DELETE SET NULL;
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
                SELECT 1 FROM pg_constraint
                WHERE conname = 'fk_tbl_requisitions_approved_by'
              ) THEN
                ALTER TABLE tbl_requisitions
                ADD CONSTRAINT fk_tbl_requisitions_approved_by
                FOREIGN KEY (fld_approved_by) REFERENCES tbl_users(fld_id) ON DELETE SET NULL;
              END IF;
            END $$;
            """
        )
    )

    # Ensure code uniqueness for new API behavior.
    conn.execute(sa.text("CREATE UNIQUE INDEX IF NOT EXISTS uq_tbl_requisitions_fld_req_code ON tbl_requisitions (fld_req_code)"))

    # Tighten non-null constraints after backfill.
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ALTER COLUMN fld_req_code SET NOT NULL"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ALTER COLUMN fld_job_title SET NOT NULL"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ALTER COLUMN fld_no_of_openings SET NOT NULL"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ALTER COLUMN fld_priority SET NOT NULL"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ALTER COLUMN fld_status SET NOT NULL"))
    conn.execute(sa.text("ALTER TABLE tbl_requisitions ALTER COLUMN fld_is_deleted SET NOT NULL"))


def downgrade() -> None:
    # Compatibility migration; no destructive rollback.
    pass
