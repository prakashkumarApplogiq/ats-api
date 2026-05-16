"""company jobs industry upgrade

Revision ID: 017_company_jobs_industry_upgrade
Revises: 016_seed_top_100_india_cities
Create Date: 2026-04-27
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op


revision = "017_company_jobs_industry_upgrade"
down_revision = "016_seed_top_100_india_cities"
branch_labels = None
depends_on = None


INDUSTRIES = [
    "Technology",
    "IT Services",
    "Healthcare",
    "Finance",
    "Education",
    "Retail",
    "Construction",
    "HR & Recruitment",
    "Marketing",
]


def upgrade() -> None:
    op.create_table(
        "tbl_industries",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_name", sa.String(length=120), nullable=False, unique=True),
        sa.Column("fld_is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_industries_fld_name", "tbl_industries", ["fld_name"], unique=False)

    op.add_column("tbl_jobs", sa.Column("fld_industry", sa.String(length=120), nullable=False, server_default=""))
    op.add_column("tbl_jobs", sa.Column("fld_locations", sa.String(length=1500), nullable=False, server_default="[]"))
    op.add_column("tbl_jobs", sa.Column("fld_skills", sa.String(length=2000), nullable=False, server_default="[]"))

    op.drop_column("tbl_companies", "fld_subscription")

    conn = op.get_bind()
    now = datetime.now(timezone.utc)
    table = sa.table(
        "tbl_industries",
        sa.column("fld_id", sa.Uuid()),
        sa.column("fld_name", sa.String()),
        sa.column("fld_is_active", sa.Boolean()),
        sa.column("fld_is_deleted", sa.Boolean()),
        sa.column("fld_created_at", sa.DateTime(timezone=True)),
        sa.column("fld_updated_at", sa.DateTime(timezone=True)),
    )
    rows = [
        {
            "fld_id": uuid.uuid4(),
            "fld_name": name,
            "fld_is_active": True,
            "fld_is_deleted": False,
            "fld_created_at": now,
            "fld_updated_at": now,
        }
        for name in INDUSTRIES
    ]
    op.bulk_insert(table, rows)

    # Align existing companies/jobs with seeded names where possible.
    conn.execute(
        sa.text(
            "update tbl_companies set fld_industry = 'Technology' where coalesce(trim(fld_industry), '') = ''"
        )
    )
    conn.execute(
        sa.text("update tbl_jobs set fld_industry = 'Technology' where coalesce(trim(fld_industry), '') = ''")
    )
    conn.execute(sa.text("update tbl_jobs set fld_locations = '[]' where fld_locations is null"))
    conn.execute(sa.text("update tbl_jobs set fld_skills = '[]' where fld_skills is null"))


def downgrade() -> None:
    op.add_column(
        "tbl_companies",
        sa.Column("fld_subscription", sa.String(length=40), nullable=False, server_default="Free"),
    )
    op.drop_column("tbl_jobs", "fld_skills")
    op.drop_column("tbl_jobs", "fld_locations")
    op.drop_column("tbl_jobs", "fld_industry")
    op.drop_index("ix_tbl_industries_fld_name", table_name="tbl_industries")
    op.drop_table("tbl_industries")

