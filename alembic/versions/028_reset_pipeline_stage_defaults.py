"""reset pipeline stage defaults

Revision ID: 028
Revises: 027_backfill_interview_columns
Create Date: 2026-04-29
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "028"
down_revision = "027_backfill_interview_columns"
branch_labels = None
depends_on = None

_NEW_STAGES = [
    ("Sourced",    1, True,  "violet"),
    ("Screened",   2, True,  "blue"),
    ("InProgress", 3, False, "sky"),
    ("Hold",       4, False, "amber"),
    ("Offered",    5, False, "fuchsia"),
    ("Onboarded",  6, True,  "emerald"),
    ("Dropout",    7, False, "rose"),
]


def upgrade() -> None:
    conn = op.get_bind()

    # Ensure tbl_system_settings exists (may have been skipped when stamping to 024)
    conn.execute(sa.text("""
        CREATE TABLE IF NOT EXISTS tbl_system_settings (
            fld_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            fld_key VARCHAR(100) NOT NULL UNIQUE,
            fld_value TEXT,
            fld_description VARCHAR(255),
            fld_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """))

    # Ensure tbl_pipeline_stages exists (may have been skipped when stamping to 024)
    conn.execute(sa.text("""
        CREATE TABLE IF NOT EXISTS tbl_pipeline_stages (
            fld_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            fld_stage_name VARCHAR(100) NOT NULL,
            fld_stage_order INTEGER NOT NULL,
            fld_is_mandatory BOOLEAN NOT NULL DEFAULT FALSE,
            fld_color VARCHAR(50),
            fld_created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """))

    # Remove old default stages if still present
    conn.execute(sa.text(
        "DELETE FROM tbl_pipeline_stages WHERE fld_stage_name IN ('Interview', 'Technical Test', 'Hired', 'Rejected')"
    ))

    # Upsert new default stages
    for name, order, mandatory, color in _NEW_STAGES:
        exists = conn.execute(
            sa.text("SELECT COUNT(*) FROM tbl_pipeline_stages WHERE fld_stage_name = :name"),
            {"name": name},
        ).scalar()
        if not exists:
            conn.execute(sa.text(
                "INSERT INTO tbl_pipeline_stages (fld_id, fld_stage_name, fld_stage_order, fld_is_mandatory, fld_color, fld_created_at) "
                "VALUES (gen_random_uuid(), :name, :order, :mandatory, :color, NOW())"
            ), {"name": name, "order": order, "mandatory": mandatory, "color": color})
        else:
            conn.execute(sa.text(
                "UPDATE tbl_pipeline_stages SET fld_stage_order=:order, fld_is_mandatory=:mandatory, fld_color=:color WHERE fld_stage_name=:name"
            ), {"name": name, "order": order, "mandatory": mandatory, "color": color})


def downgrade() -> None:
    pass
