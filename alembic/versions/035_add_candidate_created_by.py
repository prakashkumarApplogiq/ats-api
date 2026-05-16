"""add candidate created_by

Revision ID: 035_add_candidate_created_by
Revises: 034_candidate_experience_long_text
Create Date: 2026-05-05
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision = "035_add_candidate_created_by"
down_revision = "034_candidate_experience_long_text"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Use batch_alter_table for SQLite compatibility and safe FK creation.
    with op.batch_alter_table("tbl_candidates") as batch_op:
        batch_op.add_column(sa.Column("fld_created_by", sa.Uuid(), nullable=True))
        batch_op.create_foreign_key(
            "fk_tbl_candidates_fld_created_by_tbl_users",
            "tbl_users",
            ["fld_created_by"],
            ["fld_id"],
            ondelete="SET NULL",
        )
        batch_op.create_index("ix_tbl_candidates_fld_created_by", ["fld_created_by"])


def downgrade() -> None:
    with op.batch_alter_table("tbl_candidates") as batch_op:
        batch_op.drop_index("ix_tbl_candidates_fld_created_by")
        batch_op.drop_constraint("fk_tbl_candidates_fld_created_by_tbl_users", type_="foreignkey")
        batch_op.drop_column("fld_created_by")

