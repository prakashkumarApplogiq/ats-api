"""make legacy fld_code nullable on requisitions

Revision ID: 038_fix_requisition_fld_code_nullable
Revises: 037_requisition_job_draft
Create Date: 2026-05-06
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "038_fix_requisition_fld_code_nullable"
down_revision = "037_requisition_job_draft"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    # Some legacy deployments still have tbl_requisitions.fld_code with a NOT NULL
    # constraint, while the application now writes fld_req_code only.
    #
    # To preserve backward compatibility, we:
    # - backfill fld_code from fld_req_code where possible
    # - drop the NOT NULL constraint so inserts via new code path succeed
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
                  AND column_name = 'fld_code'
              ) THEN
                EXECUTE 'UPDATE tbl_requisitions SET fld_code = COALESCE(fld_code, fld_req_code) WHERE fld_code IS NULL';
                EXECUTE 'ALTER TABLE tbl_requisitions ALTER COLUMN fld_code DROP NOT NULL';
              END IF;
            END $$;
            """
        )
    )


def downgrade() -> None:
    # Non-destructive compatibility fix; do not re-introduce NOT NULL.
    pass

