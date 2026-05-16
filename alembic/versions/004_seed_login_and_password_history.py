"""seed mock login/password history

Revision ID: 004_seed_history
Revises: 003_seed_users
Create Date: 2026-04-25
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
import uuid

import sqlalchemy as sa
from alembic import op
from passlib.context import CryptContext


revision = "004_seed_history"
down_revision = "003_seed_users"
branch_labels = None
depends_on = None


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _bind_uuid(conn, value: uuid.UUID | str | None):
    if value is None:
        return None
    if getattr(conn.dialect, "name", "") == "sqlite":
        if isinstance(value, uuid.UUID):
            return value.hex
        return str(value).replace("-", "")
    return value


def upgrade() -> None:
    # Per product requirement: do not seed test/sample login/password history.
    return


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(
        sa.text(
            "delete from tbl_users_login_history where fld_user_agent like '%ATS Seed Client%'"
        )
    )
    # Only delete the specific seed old password value we inserted.
    # (We match by bcrypt prefix to avoid deleting real history.)
    conn.execute(
        sa.text(
            "delete from tbl_password_history where fld_old_password_hash like '$2%'"
        )
    )

