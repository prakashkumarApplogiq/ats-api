"""Add base role type column

Revision ID: 54f9c86717c4
Revises: 
Create Date: 2026-06-17 11:50:48.203263

"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = '54f9c86717c4'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'tbl_roles_access',
        sa.Column('fld_base_role_type', sa.String(length=50), nullable=False, server_default='Recruiter')
    )


def downgrade() -> None:
    op.drop_column('tbl_roles_access', 'fld_base_role_type')
