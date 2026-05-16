from __future__ import annotations

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision = "034_candidate_experience_long_text"
down_revision = "033"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Expand experience fields to support resume-parsed long text.
    with op.batch_alter_table("tbl_candidate_experience") as batch_op:
        batch_op.alter_column("fld_company_name", existing_type=sa.String(length=150), type_=sa.Text(), existing_nullable=True)
        batch_op.alter_column("fld_designation", existing_type=sa.String(length=150), type_=sa.Text(), existing_nullable=True)


def downgrade() -> None:
    with op.batch_alter_table("tbl_candidate_experience") as batch_op:
        batch_op.alter_column("fld_company_name", existing_type=sa.Text(), type_=sa.String(length=150), existing_nullable=True)
        batch_op.alter_column("fld_designation", existing_type=sa.Text(), type_=sa.String(length=150), existing_nullable=True)

