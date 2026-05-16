"""make legacy fld_role nullable on requisitions

Revision ID: 039_fix_requisition_fld_role_nullable
Revises: 038_fix_requisition_fld_code_nullable
Create Date: 2026-05-06
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "039_fix_requisition_fld_role_nullable"
down_revision = "038_fix_requisition_fld_code_nullable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    # Legacy deployments may still have tbl_requisitions.fld_role with NOT NULL
    # from older schema where "role" was the required title field.
    #
    # The current application uses fld_job_title instead, so we:
    # - backfill fld_role from fld_job_title when possible
    # - drop NOT NULL to allow inserts that omit legacy column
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
                  AND column_name = 'fld_role'
              ) THEN
                EXECUTE 'UPDATE tbl_requisitions SET fld_role = COALESCE(fld_role, fld_job_title) WHERE fld_role IS NULL';
                EXECUTE 'ALTER TABLE tbl_requisitions ALTER COLUMN fld_role DROP NOT NULL';
              END IF;
            END $$;
            """
        )
    )


def downgrade() -> None:
    # Non-destructive compatibility fix; do not re-introduce NOT NULL.
    pass

