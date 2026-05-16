"""add candidate source field

Revision ID: 009_add_candidate_source_field
Revises: 55a1a1fed321
Create Date: 2026-04-26
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "009_add_candidate_source_field"
down_revision = "55a1a1fed321"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tbl_candidates", sa.Column("fld_source", sa.String(length=30), nullable=True))
    op.create_index("idx_candidates_source", "tbl_candidates", ["fld_source"])


def downgrade() -> None:
    try:
        op.drop_index("idx_candidates_source", table_name="tbl_candidates")
    except Exception:
        pass
    op.drop_column("tbl_candidates", "fld_source")

