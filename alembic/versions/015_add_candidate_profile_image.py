"""add candidate profile image field

Revision ID: 015_add_candidate_profile_image
Revises: 014_purge_more_user_ids_batch2
Create Date: 2026-04-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "015_add_candidate_profile_image"
down_revision = "014_purge_more_user_ids_batch2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tbl_candidates", sa.Column("fld_profile_image", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("tbl_candidates", "fld_profile_image")
