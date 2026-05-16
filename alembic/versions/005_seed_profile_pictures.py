"""seed profile pictures for mock users

Revision ID: 005_seed_profile_pictures
Revises: 004_seed_history
Create Date: 2026-04-25
"""

from __future__ import annotations

from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op


revision = "005_seed_profile_pictures"
down_revision = "004_seed_history"
branch_labels = None
depends_on = None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def upgrade() -> None:
    conn = op.get_bind()
    users = conn.execute(
        sa.text(
            """
            select fld_id
            from tbl_users
            where fld_is_deleted=false
            order by fld_email
            """
        )
    ).fetchall()
    if not users:
        return

    avatars = [
        "/uploads/profile-picture/avatar-01.svg",
        "/uploads/profile-picture/avatar-02.svg",
        "/uploads/profile-picture/avatar-03.svg",
        "/uploads/profile-picture/avatar-04.svg",
        "/uploads/profile-picture/avatar-05.svg",
    ]
    now = _utcnow()

    for idx, (user_id,) in enumerate(users):
        conn.execute(
            sa.text(
                """
                update tbl_users
                set fld_profile_picture=:pic,
                    fld_updated_at=:now
                where fld_id=:id
                """
            ),
            {"pic": avatars[idx % len(avatars)], "now": now, "id": user_id},
        )


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(
        sa.text(
            """
            update tbl_users
            set fld_profile_picture=null
            where fld_profile_picture like '/uploads/profile-picture/avatar-%'
            """
        )
    )

