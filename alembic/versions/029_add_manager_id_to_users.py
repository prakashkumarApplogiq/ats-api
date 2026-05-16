"""add fld_manager_id to tbl_users

Revision ID: 029
Revises: 028
Create Date: 2026-04-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "029"
down_revision = "028"

branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    try:
        conn.execute(sa.text(
            "ALTER TABLE tbl_users ADD COLUMN IF NOT EXISTS fld_manager_id UUID "
            "REFERENCES tbl_users(fld_id) ON DELETE SET NULL"
        ))
    except Exception:
        pass


def downgrade() -> None:
    conn = op.get_bind()
    try:
        conn.execute(sa.text("ALTER TABLE tbl_users DROP COLUMN IF EXISTS fld_manager_id"))
    except Exception:
        pass
