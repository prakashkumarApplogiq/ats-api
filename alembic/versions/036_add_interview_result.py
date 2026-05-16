"""add interview result

Revision ID: 036_add_interview_result
Revises: 035_add_candidate_created_by
Create Date: 2026-05-05
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision = "036_add_interview_result"
down_revision = "035_add_candidate_created_by"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("tbl_interviews") as batch_op:
        batch_op.add_column(sa.Column("fld_result", sa.String(length=20), nullable=True))
        batch_op.create_index("ix_tbl_interviews_fld_result", ["fld_result"])


def downgrade() -> None:
    with op.batch_alter_table("tbl_interviews") as batch_op:
        batch_op.drop_index("ix_tbl_interviews_fld_result")
        batch_op.drop_column("fld_result")

