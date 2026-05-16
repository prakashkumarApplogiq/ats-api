"""add dob and gender to candidates

Revision ID: 022_add_candidate_dob_gender
Revises: 021_saved_searches_talent_pools
Create Date: 2026-04-28
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "022_add_candidate_dob_gender"
down_revision = "021_saved_searches_talent_pools"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tbl_candidates", sa.Column("fld_dob", sa.Date(), nullable=True))
    op.add_column("tbl_candidates", sa.Column("fld_gender", sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column("tbl_candidates", "fld_gender")
    op.drop_column("tbl_candidates", "fld_dob")
