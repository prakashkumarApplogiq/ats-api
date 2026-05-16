"""drop legacy users table

Revision ID: 002_drop_legacy_users_table
Revises: 001_create_user_tables
Create Date: 2026-04-25
"""

from __future__ import annotations

from alembic import op


revision = "002_drop_legacy_users_table"
down_revision = "001_create_user_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Legacy prototype table (pre-PDF schema). Safe to drop if present.
    op.execute("DROP TABLE IF EXISTS users")


def downgrade() -> None:
    # No downgrade: legacy table is intentionally removed.
    pass

