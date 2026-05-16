"""make legacy fld_dept nullable on requisitions

Revision ID: 040_fix_requisition_fld_dept_nullable
Revises: 039_fix_requisition_fld_role_nullable
Create Date: 2026-05-06
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "040_fix_requisition_fld_dept_nullable"
down_revision = "039_fix_requisition_fld_role_nullable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    # Legacy deployments may still have tbl_requisitions.fld_dept with NOT NULL
    # from older schema where "dept" was used (now mapped to fld_industry).
    #
    # The current application uses fld_industry instead, so:
    # - backfill fld_dept from fld_industry when possible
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
                  AND column_name = 'fld_dept'
              ) THEN
                EXECUTE 'UPDATE tbl_requisitions SET fld_dept = COALESCE(fld_dept, fld_industry) WHERE fld_dept IS NULL';
                EXECUTE 'ALTER TABLE tbl_requisitions ALTER COLUMN fld_dept DROP NOT NULL';
              END IF;
            END $$;
            """
        )
    )


def downgrade() -> None:
    # Non-destructive compatibility fix; do not re-introduce NOT NULL.
    pass

