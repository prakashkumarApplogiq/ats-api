"""make legacy fld_recruiter nullable on requisitions

Revision ID: 042_fix_requisition_fld_recruiter_nullable
Revises: 041_fix_requisition_fld_company_nullable
Create Date: 2026-05-06
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "042_fix_requisition_fld_recruiter_nullable"
down_revision = "041_fix_requisition_fld_company_nullable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    # Legacy deployments may still have tbl_requisitions.fld_recruiter with NOT NULL
    # from older schema where the recruiter identity was stored as free-text.
    #
    # The current application stores raised_by user id (fld_raised_by) instead, so:
    # - backfill fld_recruiter from fld_raised_by when possible (stringified UUID)
    # - drop NOT NULL so inserts can omit the legacy field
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
                  AND column_name = 'fld_recruiter'
              ) THEN
                EXECUTE 'UPDATE tbl_requisitions SET fld_recruiter = COALESCE(fld_recruiter, fld_raised_by::text) WHERE fld_recruiter IS NULL';
                EXECUTE 'ALTER TABLE tbl_requisitions ALTER COLUMN fld_recruiter DROP NOT NULL';
              END IF;
            END $$;
            """
        )
    )


def downgrade() -> None:
    # Non-destructive compatibility fix; do not re-introduce NOT NULL.
    pass

