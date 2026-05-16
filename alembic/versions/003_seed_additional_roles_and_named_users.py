"""seed additional roles and named users

Revision ID: 003_seed_users
Revises: 002_drop_legacy_users_table
Create Date: 2026-04-25
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import uuid

import sqlalchemy as sa
from alembic import op
from passlib.context import CryptContext


# revision identifiers, used by Alembic.
revision = "003_seed_users"
down_revision = "002_drop_legacy_users_table"
branch_labels = None
depends_on = None


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _bind_uuid(conn, value: uuid.UUID | str | None):
    if value is None:
        return None
    # SQLite DBAPI can't bind uuid.UUID directly.
    if getattr(conn.dialect, "name", "") == "sqlite":
        if isinstance(value, uuid.UUID):
            return value.hex
        # if a string uuid is provided, normalize to hex-without-dashes
        return str(value).replace("-", "")
    return value


def _ensure_role(conn, role_name: str, permissions: dict[str, str]) -> uuid.UUID:
    existing = conn.execute(
        sa.text(
            "select fld_role_id from tbl_roles_access "
            "where fld_role_name = :name and fld_is_deleted = false "
            "limit 1"
        ),
        {"name": role_name},
    ).fetchone()
    if existing and existing[0]:
        return existing[0]

    role_id = uuid.uuid4()
    now = _utcnow()
    conn.execute(
        sa.text(
            """
            insert into tbl_roles_access (
              fld_role_id, fld_role_name, fld_description, fld_permissions,
              fld_is_active, fld_is_deleted, fld_created_at, fld_updated_at
            ) values (
              :id, :name, :desc, :perms,
              true, false, :now, :now
            )
            """
        ),
        {
            "id": _bind_uuid(conn, role_id),
            "name": role_name,
            "desc": None,
            "perms": json.dumps(permissions),
            "now": now,
        },
    )
    return role_id


def _get_dept_id(conn, dept_name: str) -> uuid.UUID:
    row = conn.execute(
        sa.text(
            "select fld_department_id from tbl_departments "
            "where fld_department_name = :name and fld_is_deleted = false "
            "limit 1"
        ),
        {"name": dept_name},
    ).fetchone()
    if not row or not row[0]:
        raise RuntimeError(f"Department not found: {dept_name}")
    return row[0]


def _get_city_id(conn) -> uuid.UUID:
    row = conn.execute(
        sa.text("select fld_city_id from tbl_cities where fld_is_deleted = false order by fld_city_name limit 1")
    ).fetchone()
    if not row or not row[0]:
        raise RuntimeError("No city found to assign users")
    return row[0]


def _upsert_user(
    conn,
    *,
    employee_id: str,
    email: str,
    password: str,
    firstname: str,
    lastname: str,
    role_id: uuid.UUID,
    department_id: uuid.UUID,
    city_id: uuid.UUID,
    mobile: str,
) -> None:
    now = _utcnow()
    password_hash = pwd_context.hash(password)
    existing = conn.execute(
        sa.text(
            "select fld_id from tbl_users where fld_email = :email and fld_is_deleted = false limit 1"
        ),
        {"email": email},
    ).fetchone()

    if existing and existing[0]:
        conn.execute(
            sa.text(
                """
                update tbl_users set
                  fld_employee_id = :employee_id,
                  fld_password_hash = :password_hash,
                  fld_firstname = :firstname,
                  fld_lastname = :lastname,
                  fld_role_id = :role_id,
                  fld_department_id = :department_id,
                  fld_city_id = :city_id,
                  fld_mobile = :mobile,
                  fld_is_active = true,
                  fld_failed_login_attempts = 0,
                  fld_lockout_until = null,
                  fld_updated_at = :now
                where fld_id = :id
                """
            ),
            {
                "id": _bind_uuid(conn, existing[0]),
                "employee_id": employee_id,
                "password_hash": password_hash,
                "firstname": firstname,
                "lastname": lastname,
                "role_id": _bind_uuid(conn, role_id),
                "department_id": _bind_uuid(conn, department_id),
                "city_id": _bind_uuid(conn, city_id),
                "mobile": mobile,
                "now": now,
            },
        )
        return

    conn.execute(
        sa.text(
            """
            insert into tbl_users (
              fld_id, fld_employee_id, fld_email, fld_password_hash,
              fld_password_hint, fld_profile_picture,
              fld_firstname, fld_lastname,
              fld_role_id, fld_department_id,
              fld_mobile, fld_address, fld_city_id,
              fld_is_active, fld_failed_login_attempts, fld_lockout_until,
              fld_is_deleted, fld_last_login_at,
              fld_created_at, fld_updated_at
            ) values (
              :id, :employee_id, :email, :password_hash,
              null, null,
              :firstname, :lastname,
              :role_id, :department_id,
              :mobile, null, :city_id,
              true, 0, null,
              false, null,
              :now, :now
            )
            """
        ),
        {
            "id": _bind_uuid(conn, uuid.uuid4()),
            "employee_id": employee_id,
            "email": email,
            "password_hash": password_hash,
            "firstname": firstname,
            "lastname": lastname,
            "role_id": _bind_uuid(conn, role_id),
            "department_id": _bind_uuid(conn, department_id),
            "mobile": mobile,
            "city_id": _bind_uuid(conn, city_id),
            "now": now,
        },
    )


def upgrade() -> None:
    conn = op.get_bind()

    # keep permissions simple/safe for these new roles (View everywhere)
    view_all = {
        "User Management": "View",
        "Candidate Management": "View",
        "Job Management": "View",
        "Client Management": "View",
        "Reports": "View",
        "Settings": "View",
    }
    hr_manager_role_id = _ensure_role(conn, "HR Manager", view_all)
    bde_manager_role_id = _ensure_role(conn, "BDE Manager", view_all)

    admin_role_id = conn.execute(
        sa.text(
            "select fld_role_id from tbl_roles_access where fld_role_name='Admin' and fld_is_deleted=false limit 1"
        )
    ).scalar_one()
    manager_role_id = conn.execute(
        sa.text(
            "select fld_role_id from tbl_roles_access where fld_role_name='Manager' and fld_is_deleted=false limit 1"
        )
    ).scalar_one()

    dept_mgmt = _get_dept_id(conn, "Management")
    dept_hr = _get_dept_id(conn, "HR")
    city_id = _get_city_id(conn)

    # Required named users (passwords exactly as requested)
    _upsert_user(
        conn,
        employee_id="EMP-1001",
        email="manoj.kumar@ats.com",
        password="manoj@2026",
        firstname="Manoj",
        lastname="Kumar",
        role_id=admin_role_id,
        department_id=dept_mgmt,
        city_id=city_id,
        mobile="+919900000001",
    )
    _upsert_user(
        conn,
        employee_id="EMP-1002",
        email="soorya@ats.com",
        password="soorya@2026",
        firstname="Soorya",
        lastname="K",
        role_id=manager_role_id,
        department_id=dept_mgmt,
        city_id=city_id,
        mobile="+919900000002",
    )
    _upsert_user(
        conn,
        employee_id="EMP-1003",
        email="nivetha@ats.com",
        password="nivetha@2026",
        firstname="Nivetha",
        lastname="S",
        role_id=hr_manager_role_id,
        department_id=dept_hr,
        city_id=city_id,
        mobile="+919900000003",
    )
    _upsert_user(
        conn,
        employee_id="EMP-1004",
        email="sudhakar@ats.com",
        password="suthakar@2026",
        firstname="Sudhakar",
        lastname="R",
        role_id=bde_manager_role_id,
        department_id=dept_mgmt,
        city_id=city_id,
        mobile="+919900000004",
    )


def downgrade() -> None:
    conn = op.get_bind()
    # Only remove the specific named + sample users we inserted (by email).
    emails = [
        "manoj.kumar@ats.com",
        "soorya@ats.com",
        "nivetha@ats.com",
        "sudhakar@ats.com",
    ]
    conn.execute(sa.text("delete from tbl_users where fld_email = any(:emails)"), {"emails": emails})

    # Remove roles only if no users reference them.
    for role_name in ["HR Manager", "BDE Manager"]:
        role_id = conn.execute(
            sa.text(
                "select fld_role_id from tbl_roles_access where fld_role_name = :n and fld_is_deleted=false limit 1"
            ),
            {"n": role_name},
        ).scalar()
        if not role_id:
            continue
        used = conn.execute(sa.text("select count(1) from tbl_users where fld_role_id = :id"), {"id": role_id}).scalar()
        if used and int(used) > 0:
            continue
        conn.execute(
            sa.text("delete from tbl_roles_access where fld_role_id = :id"),
            {"id": role_id},
        )

