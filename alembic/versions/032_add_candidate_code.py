"""add candidate business code

Revision ID: 032
Revises: 031
Create Date: 2026-04-29
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "032"
down_revision = "031"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("ALTER TABLE tbl_candidates ADD COLUMN IF NOT EXISTS fld_candidate_code VARCHAR(50)"))
    conn.execute(
        sa.text(
            """
            WITH ranked AS (
              SELECT fld_id, ROW_NUMBER() OVER (ORDER BY fld_created_at ASC, fld_id ASC) AS rn
              FROM tbl_candidates
              WHERE coalesce(fld_is_deleted, false) = false
            )
            UPDATE tbl_candidates c
            SET fld_candidate_code = 'CA' || LPAD(CAST(r.rn AS text), 4, '0')
            FROM ranked r
            WHERE c.fld_id = r.fld_id
              AND c.fld_candidate_code IS NULL
            """
        )
    )
    conn.execute(
        sa.text(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_tbl_candidates_fld_candidate_code ON tbl_candidates (fld_candidate_code)"
        )
    )


def downgrade() -> None:
    # Compatibility migration; no destructive rollback.
    pass
