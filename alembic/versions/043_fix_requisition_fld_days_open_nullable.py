"""make legacy fld_days_open nullable with default on requisitions

Revision ID: 043_fix_requisition_fld_days_open_nullable
Revises: 042_fix_requisition_fld_recruiter_nullable
Create Date: 2026-05-06
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "043_fix_requisition_fld_days_open_nullable"
down_revision = "042_fix_requisition_fld_recruiter_nullable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    # Legacy deployments may still have tbl_requisitions.fld_days_open with NOT NULL
    # from older schema. The current application does not set this derived field on insert.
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
                  AND column_name = 'fld_days_open'
              ) THEN
                EXECUTE '
                  UPDATE tbl_requisitions
                  SET fld_days_open = CASE
                    WHEN fld_open_date IS NOT NULL THEN
                      GREATEST(0, (CURRENT_DATE - fld_open_date)::integer)
                    WHEN fld_created_at IS NOT NULL THEN
                      GREATEST(0, (CURRENT_DATE - fld_created_at::date)::integer)
                    ELSE 0
                  END
                  WHERE fld_days_open IS NULL
                ';
                EXECUTE 'ALTER TABLE tbl_requisitions ALTER COLUMN fld_days_open DROP NOT NULL';
                EXECUTE 'ALTER TABLE tbl_requisitions ALTER COLUMN fld_days_open SET DEFAULT 0';
              END IF;
            END $$;
            """
        )
    )


def downgrade() -> None:
    # Non-destructive compatibility fix; do not re-introduce NOT NULL.
    pass
