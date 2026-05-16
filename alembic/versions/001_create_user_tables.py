"""create user module tables

Revision ID: 001_create_user_tables
Revises:
Create Date: 2026-04-25
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision = "001_create_user_tables"
down_revision = None
branch_labels = None
depends_on = None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def upgrade() -> None:
    # 1) tbl_cities
    op.create_table(
        "tbl_cities",
        sa.Column("fld_city_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_city_name", sa.String(length=50), nullable=False),
        sa.Column("fld_state", sa.String(length=50), nullable=True),
        sa.Column("fld_country", sa.String(length=50), nullable=True),
        sa.Column("fld_is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 2) tbl_departments
    op.create_table(
        "tbl_departments",
        sa.Column("fld_department_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_department_name", sa.String(length=50), nullable=False),
        sa.Column("fld_is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("fld_department_name", name="uq_departments_name"),
    )

    # 3) tbl_roles_access
    op.create_table(
        "tbl_roles_access",
        sa.Column("fld_role_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_role_name", sa.String(length=50), nullable=False),
        sa.Column("fld_description", sa.String(length=200), nullable=True),
        sa.Column("fld_permissions", sa.JSON(), nullable=False),
        sa.Column("fld_is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("fld_role_name", name="uq_roles_name"),
    )

    # 4) tbl_users
    op.create_table(
        "tbl_users",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_employee_id", sa.String(length=50), nullable=False),
        sa.Column("fld_email", sa.String(length=255), nullable=False),
        sa.Column("fld_password_hash", sa.String(length=255), nullable=False),
        sa.Column("fld_password_hint", sa.String(length=100), nullable=True),
        sa.Column("fld_profile_picture", sa.String(length=500), nullable=True),
        sa.Column("fld_firstname", sa.String(length=50), nullable=False),
        sa.Column("fld_lastname", sa.String(length=50), nullable=False),
        sa.Column("fld_role_id", sa.Uuid(), sa.ForeignKey("tbl_roles_access.fld_role_id"), nullable=False),
        sa.Column(
            "fld_department_id",
            sa.Uuid(),
            sa.ForeignKey("tbl_departments.fld_department_id"),
            nullable=False,
        ),
        sa.Column("fld_mobile", sa.String(length=20), nullable=False),
        sa.Column("fld_address", sa.String(length=200), nullable=True),
        sa.Column("fld_city_id", sa.Uuid(), sa.ForeignKey("tbl_cities.fld_city_id"), nullable=False),
        sa.Column("fld_is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("fld_failed_login_attempts", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("fld_lockout_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5) tbl_users_login_history
    op.create_table(
        "tbl_users_login_history",
        sa.Column("fld_login_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_userid", sa.Uuid(), sa.ForeignKey("tbl_users.fld_id"), nullable=False),
        sa.Column("fld_login_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_ip_address", sa.String(length=45), nullable=False),
        sa.Column("fld_user_agent", sa.String(length=500), nullable=True),
        sa.Column("fld_device_info", sa.String(length=200), nullable=True),
        sa.Column("fld_refresh_token", sa.String(length=500), nullable=True),
        sa.Column("fld_is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 6) tbl_password_history
    op.create_table(
        "tbl_password_history",
        sa.Column("fld_history_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_userid", sa.Uuid(), sa.ForeignKey("tbl_users.fld_id"), nullable=False),
        sa.Column("fld_old_password_hash", sa.String(length=255), nullable=False),
        sa.Column("fld_changed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # OTP table (needed for reset flow)
    op.create_table(
        "tbl_password_reset_otps",
        sa.Column("fld_otp_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_userid", sa.Uuid(), sa.ForeignKey("tbl_users.fld_id"), nullable=False),
        sa.Column("fld_otp_hash", sa.String(length=255), nullable=False),
        sa.Column("fld_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_is_used", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
    )

    # Indexes per PDF
    # NOTE: partial indexes are supported in Postgres; for SQLite these will be ignored or fail.
    # We'll create them as normal indexes in SQLite-friendly environments by omitting the WHERE clause
    # via backend code (done later). Here we keep the intent for Postgres.
    op.execute(
        "CREATE UNIQUE INDEX idx_users_email ON tbl_users(fld_email) WHERE fld_is_deleted = false"
    )
    op.execute(
        "CREATE UNIQUE INDEX idx_users_employee_id ON tbl_users(fld_employee_id) WHERE fld_is_deleted = false"
    )
    op.create_index("idx_users_role_dept", "tbl_users", ["fld_role_id", "fld_department_id"])
    op.create_index("idx_users_created", "tbl_users", ["fld_created_at"])
    op.create_index("idx_login_history_userid", "tbl_users_login_history", ["fld_userid", "fld_is_active"])

    # Seed data
    now = _utcnow()

    # departments
    dept_ids = {name: uuid.uuid4() for name in ["HR", "Recruitment", "Sales", "Management"]}
    op.bulk_insert(
        sa.table(
            "tbl_departments",
            sa.column("fld_department_id", sa.Uuid()),
            sa.column("fld_department_name", sa.String()),
            sa.column("fld_is_active", sa.Boolean()),
            sa.column("fld_is_deleted", sa.Boolean()),
            sa.column("fld_created_at", sa.DateTime(timezone=True)),
            sa.column("fld_updated_at", sa.DateTime(timezone=True)),
        ),
        [
            {
                "fld_department_id": dept_ids[name],
                "fld_department_name": name,
                "fld_is_active": True,
                "fld_is_deleted": False,
                "fld_created_at": now,
                "fld_updated_at": now,
            }
            for name in dept_ids
        ],
    )

    # a few starter cities (minimal, can be extended later)
    city_ids = {name: uuid.uuid4() for name in ["Bengaluru", "Hyderabad", "Pune", "Chennai"]}
    op.bulk_insert(
        sa.table(
            "tbl_cities",
            sa.column("fld_city_id", sa.Uuid()),
            sa.column("fld_city_name", sa.String()),
            sa.column("fld_state", sa.String()),
            sa.column("fld_country", sa.String()),
            sa.column("fld_is_active", sa.Boolean()),
            sa.column("fld_is_deleted", sa.Boolean()),
            sa.column("fld_created_at", sa.DateTime(timezone=True)),
            sa.column("fld_updated_at", sa.DateTime(timezone=True)),
        ),
        [
            {
                "fld_city_id": city_ids[name],
                "fld_city_name": name,
                "fld_state": None,
                "fld_country": "India",
                "fld_is_active": True,
                "fld_is_deleted": False,
                "fld_created_at": now,
                "fld_updated_at": now,
            }
            for name in city_ids
        ],
    )

    all_modules = {
        "User Management": "Full",
        "Candidate Management": "Full",
        "Job Management": "Full",
        "Client Management": "Full",
        "Reports": "Full",
        "Settings": "Full",
    }

    roles = [
        ("Admin", {"User Management": "Full", "Candidate Management": "Full", "Job Management": "Full", "Client Management": "Full", "Reports": "Full", "Settings": "Full"}),
        ("Manager", {k: "View" for k in all_modules.keys()}),
        ("Recruiter", {"User Management": "None", "Candidate Management": "Full", "Job Management": "View", "Client Management": "View", "Reports": "None", "Settings": "None"}),
    ]
    op.bulk_insert(
        sa.table(
            "tbl_roles_access",
            sa.column("fld_role_id", sa.Uuid()),
            sa.column("fld_role_name", sa.String()),
            sa.column("fld_description", sa.String()),
            sa.column("fld_permissions", sa.JSON()),
            sa.column("fld_is_active", sa.Boolean()),
            sa.column("fld_is_deleted", sa.Boolean()),
            sa.column("fld_created_at", sa.DateTime(timezone=True)),
            sa.column("fld_updated_at", sa.DateTime(timezone=True)),
        ),
        [
            {
                "fld_role_id": uuid.uuid4(),
                "fld_role_name": role_name,
                "fld_description": None,
                "fld_permissions": perms,
                "fld_is_active": True,
                "fld_is_deleted": False,
                "fld_created_at": now,
                "fld_updated_at": now,
            }
            for role_name, perms in roles
        ],
    )


def downgrade() -> None:
    # drop indexes (if exist)
    try:
        op.drop_index("idx_login_history_userid", table_name="tbl_users_login_history")
    except Exception:
        pass
    try:
        op.drop_index("idx_users_created", table_name="tbl_users")
    except Exception:
        pass
    try:
        op.drop_index("idx_users_role_dept", table_name="tbl_users")
    except Exception:
        pass
    # these were created via op.execute
    for idx in ["idx_users_employee_id", "idx_users_email"]:
        try:
            op.execute(f"DROP INDEX {idx}")
        except Exception:
            pass

    op.drop_table("tbl_password_reset_otps")
    op.drop_table("tbl_password_history")
    op.drop_table("tbl_users_login_history")
    op.drop_table("tbl_users")
    op.drop_table("tbl_roles_access")
    op.drop_table("tbl_departments")
    op.drop_table("tbl_cities")

