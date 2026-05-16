"""add checklist state to hr records

Revision ID: 033
Revises: 032
Create Date: 2026-04-29
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "033"
down_revision = "032"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("ALTER TABLE tbl_hr_onboarding ADD COLUMN IF NOT EXISTS fld_checklist_state JSONB"))
    conn.execute(sa.text("ALTER TABLE tbl_hr_offboarding ADD COLUMN IF NOT EXISTS fld_checklist_state JSONB"))


def downgrade() -> None:
    # Compatibility migration; no destructive rollback.
    pass
