"""Add tbl_system_settings and tbl_pipeline_stages

Revision ID: 023_settings_pipeline_stages
Revises: 022_add_candidate_dob_gender
Create Date: 2026-04-29
"""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from alembic import op

revision = "023_settings_pipeline_stages"
down_revision = "022_add_candidate_dob_gender"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── tbl_system_settings ────────────────────────────────────────────────────
    op.create_table(
        "tbl_system_settings",
        sa.Column("fld_id", sa.Uuid(), nullable=False),
        sa.Column("fld_key", sa.String(length=100), nullable=False),
        sa.Column("fld_value", sa.Text(), nullable=True),
        sa.Column("fld_description", sa.String(length=255), nullable=True),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("fld_id"),
        sa.UniqueConstraint("fld_key"),
    )
    op.create_index("ix_tbl_system_settings_fld_key", "tbl_system_settings", ["fld_key"])

    # ── tbl_pipeline_stages ────────────────────────────────────────────────────
    op.create_table(
        "tbl_pipeline_stages",
        sa.Column("fld_id", sa.Uuid(), nullable=False),
        sa.Column("fld_stage_name", sa.String(length=100), nullable=False),
        sa.Column("fld_stage_order", sa.Integer(), nullable=False),
        sa.Column("fld_is_mandatory", sa.Boolean(), nullable=False),
        sa.Column("fld_color", sa.String(length=50), nullable=True),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("fld_id"),
    )

    # ── Seed default system settings ──────────────────────────────────────────
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)

    settings_table = sa.table(
        "tbl_system_settings",
        sa.column("fld_id", sa.Uuid()),
        sa.column("fld_key", sa.String()),
        sa.column("fld_value", sa.Text()),
        sa.column("fld_description", sa.String()),
        sa.column("fld_updated_at", sa.DateTime(timezone=True)),
    )

    op.bulk_insert(
        settings_table,
        [
            {
                "fld_id": uuid.uuid4(),
                "fld_key": "job_id_prefix",
                "fld_value": "JID",
                "fld_description": "Prefix used when auto-generating a Job ID",
                "fld_updated_at": now,
            },
            {
                "fld_id": uuid.uuid4(),
                "fld_key": "job_id_digits",
                "fld_value": "4",
                "fld_description": "Zero-padded digit count for the numeric part of a Job ID",
                "fld_updated_at": now,
            },
        ],
    )

    # ── Seed default global pipeline stages ────────────────────────────────────
    stages_table = sa.table(
        "tbl_pipeline_stages",
        sa.column("fld_id", sa.Uuid()),
        sa.column("fld_stage_name", sa.String()),
        sa.column("fld_stage_order", sa.Integer()),
        sa.column("fld_is_mandatory", sa.Boolean()),
        sa.column("fld_color", sa.String()),
        sa.column("fld_created_at", sa.DateTime(timezone=True)),
    )

    default_stages = [
        ("Sourced", 1, True, "violet"),
        ("Screened", 2, True, "blue"),
        ("Interview", 3, False, "sky"),
        ("Technical Test", 4, False, "amber"),
        ("Offered", 5, False, "fuchsia"),
        ("Hired", 6, True, "emerald"),
        ("Rejected", 7, False, "rose"),
    ]

    op.bulk_insert(
        stages_table,
        [
            {
                "fld_id": uuid.uuid4(),
                "fld_stage_name": name,
                "fld_stage_order": order,
                "fld_is_mandatory": mandatory,
                "fld_color": color,
                "fld_created_at": now,
            }
            for name, order, mandatory, color in default_stages
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_tbl_system_settings_fld_key", table_name="tbl_system_settings")
    op.drop_table("tbl_pipeline_stages")
    op.drop_table("tbl_system_settings")
