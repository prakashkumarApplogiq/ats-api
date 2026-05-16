"""make legacy fld_company nullable on requisitions

Revision ID: 041_fix_requisition_fld_company_nullable
Revises: 040_fix_requisition_fld_dept_nullable
Create Date: 2026-05-06
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "041_fix_requisition_fld_company_nullable"
down_revision = "040_fix_requisition_fld_dept_nullable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    # Legacy deployments may still have tbl_requisitions.fld_company (text) with
    # NOT NULL from older schema, while the current application stores
    # fld_company_id instead.
    #
    # Fix strategy:
    # - backfill fld_company from tbl_companies when fld_company_id is present
    # - drop NOT NULL so inserts can omit legacy field
    conn.execute(
        sa.text(
            """
            DO $$
            BEGIN
              IF EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'tbl_requisitions'
                  AND column_name = 'fld_company'
              ) THEN
                EXECUTE '
                  UPDATE tbl_requisitions r
                  SET fld_company = COALESCE(r.fld_company, c.fld_company_name, c.fld_display_name)
                  FROM tbl_companies c
                  WHERE r.fld_company_id = c.fld_id
                    AND r.fld_company IS NULL
                ';
                EXECUTE 'ALTER TABLE tbl_requisitions ALTER COLUMN fld_company DROP NOT NULL';
              END IF;
            END $$;
            """
        )
    )


def downgrade() -> None:
    # Non-destructive compatibility fix; do not re-introduce NOT NULL.
    pass

