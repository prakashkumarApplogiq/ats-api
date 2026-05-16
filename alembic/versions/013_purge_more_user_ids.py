"""purge additional user ids requested by user

Revision ID: 013_purge_more_user_ids
Revises: 012_remove_sample_users_and_purge_ids
Create Date: 2026-04-26
"""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from alembic import op


revision = "013_purge_more_user_ids"
down_revision = "012_remove_sample_users_and_purge_ids"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()

    ids = [
        "22ae194d-3d3f-430f-b4dd-fcd0d4bf9252",
        "4052fbbf-60df-4060-a200-88eff61cbce9",
        "6b8fcacb-625b-4fdd-8cc9-04025c321185",
        "9903716a-2bf1-4196-8131-51a99e996b9a",
        "b1b6c433-e63f-424c-a3d8-f850f21da943",
        "d3f7d98a-5f08-45ae-bd5c-1ed610086375",
        "f01ff0a9-773d-401a-a42c-ff3f62a5d0dd",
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

