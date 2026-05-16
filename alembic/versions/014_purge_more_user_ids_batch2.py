"""purge additional user ids requested by user (batch 2)

Revision ID: 014_purge_more_user_ids_batch2
Revises: 013_purge_more_user_ids
Create Date: 2026-04-26
"""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from alembic import op


revision = "014_purge_more_user_ids_batch2"
down_revision = "013_purge_more_user_ids"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()

    ids = [
        "670cddce-53de-4be1-a2b6-d7161c26f31e",
        "6bf52f59-b818-494a-97f7-15dc02eaf2fe",
        "80e65e28-ad87-4856-abb1-441dfd9911bf",
        "963f075e-68fc-4448-b4c3-61873d11f020",
    ]
    uuid_ids = [uuid.UUID(x) for x in ids]

    conn.execute(
        sa.text("delete from tbl_users_login_history where fld_userid = any(:ids)"),
        {"ids": uuid_ids},
    )
    conn.execute(
        sa.text("delete from tbl_password_history where fld_userid = any(:ids)"),
        {"ids": uuid_ids},
    )
    conn.execute(sa.text("delete from tbl_users where fld_id = any(:ids)"), {"ids": uuid_ids})


def downgrade() -> None:
    return

