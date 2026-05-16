"""saved searches and talent pools

Revision ID: 021_saved_searches_talent_pools
Revises: 020_candidate_search_extensions
Create Date: 2026-04-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "021_saved_searches_talent_pools"
down_revision = "020_candidate_search_extensions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"
    json_t = postgresql.JSONB(astext_type=sa.Text()) if is_pg else sa.JSON()

    op.create_table(
        "tbl_saved_searches",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_user_id", sa.Uuid(), sa.ForeignKey("tbl_users.fld_id"), nullable=False, index=True),
        sa.Column("fld_name", sa.String(length=200), nullable=False),
        sa.Column("fld_query_json", json_t, nullable=False),
        sa.Column("fld_last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "tbl_talent_pools",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_user_id", sa.Uuid(), sa.ForeignKey("tbl_users.fld_id"), nullable=False, index=True),
        sa.Column("fld_name", sa.String(length=200), nullable=False),
        sa.Column("fld_description", sa.Text(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "tbl_talent_pool_members",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_pool_id", sa.Uuid(), sa.ForeignKey("tbl_talent_pools.fld_id"), nullable=False, index=True),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=False, index=True),
        sa.Column("fld_added_by_user_id", sa.Uuid(), sa.ForeignKey("tbl_users.fld_id"), nullable=True),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("fld_pool_id", "fld_candidate_id", name="uq_pool_candidate"),
    )


def downgrade() -> None:
    op.drop_table("tbl_talent_pool_members")
    op.drop_table("tbl_talent_pools")
    op.drop_table("tbl_saved_searches")
