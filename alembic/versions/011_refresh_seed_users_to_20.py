"""refresh seeded users to 15 realistic accounts

This project initially seeded a small set of placeholder users. The UI request is:
- keep the named accounts, but avoid "test/unreal" placeholders
- keep total seeded users to ~15

Revision ID: 011_refresh_seed_users_to_20
Revises: 010_rename_phase_tables_to_tbl_prefix
Create Date: 2026-04-26
"""

from __future__ import annotations

from datetime import datetime, timezone
import uuid

import sqlalchemy as sa
from alembic import op
from passlib.context import CryptContext


revision = "011_refresh_seed_users_to_20"
down_revision = "010_rename_phase_tables_to_tbl_prefix"
branch_labels = None
depends_on = None


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _bind_uuid(conn, value: uuid.UUID | str | None):
    if value is None:
        return None
    if getattr(conn.dialect, "name", "") == "sqlite":
        if isinstance(value, uuid.UUID):
            return value.hex
        return str(value).replace("-", "")
    return value


def _get_dept_id(conn, dept_name: str):
    row = conn.execute(
        sa.text(
            "select fld_department_id from tbl_departments "
            "where fld_department_name = :name and fld_is_deleted = false limit 1"
        ),
        {"name": dept_name},
    ).fetchone()
    if not row or not row[0]:
        raise RuntimeError(f"Department not found: {dept_name}")
    return row[0]


def _get_city_id(conn):
    row = conn.execute(
        sa.text("select fld_city_id from tbl_cities where fld_is_deleted=false order by fld_city_name limit 1")
    ).fetchone()
    if not row or not row[0]:
        raise RuntimeError("No city found to assign users")
    return row[0]


def _ensure_user(
    conn,
    *,
    employee_id: str,
    email: str,
    password: str,
    firstname: str,
    lastname: str,
    role_id,
    department_id,
    city_id,
    mobile: str,
) -> None:
    now = _utcnow()
    password_hash = pwd_context.hash(password)
    existing = conn.execute(
        sa.text("select fld_id from tbl_users where fld_email=:email and fld_is_deleted=false limit 1"),
        {"email": email},
    ).fetchone()

    if existing and existing[0]:
        conn.execute(
            sa.text(
                """
                update tbl_users set
                  fld_employee_id=:employee_id,
                  fld_password_hash=:password_hash,
                  fld_firstname=:firstname,
                  fld_lastname=:lastname,
                  fld_role_id=:role_id,
                  fld_department_id=:department_id,
                  fld_city_id=:city_id,
                  fld_mobile=:mobile,
                  fld_is_active=true,
                  fld_failed_login_attempts=0,
                  fld_lockout_until=null,
                  fld_updated_at=:now
                where fld_id=:id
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

    # Remove older placeholder accounts from the initial seed set.
    remove_emails = [
        "recruiter1@ats.com",
        "recruiter2@ats.com",
        "hr1@ats.com",
        "hr2@ats.com",
        "bde1@ats.com",
        "bde2@ats.com",
        "user1@ats.com",
        "user2@ats.com",
        "user3@ats.com",
        "user4@ats.com",
        "user5@ats.com",
    ]
    # These users may be referenced by login/password history; prefer soft-delete.
    conn.execute(
        sa.text(
            """
            update tbl_users
            set fld_is_deleted=true,
                fld_is_active=false,
                fld_updated_at=:now
            where fld_email = any(:emails)
            """
        ),
        {"emails": remove_emails, "now": _utcnow()},
    )

    admin_role_id = conn.execute(
        sa.text("select fld_role_id from tbl_roles_access where fld_role_name='Admin' and fld_is_deleted=false limit 1")
    ).scalar_one()
    manager_role_id = conn.execute(
        sa.text("select fld_role_id from tbl_roles_access where fld_role_name='Manager' and fld_is_deleted=false limit 1")
    ).scalar_one()
    hr_manager_role_id = conn.execute(
        sa.text(
            "select fld_role_id from tbl_roles_access where fld_role_name='HR Manager' and fld_is_deleted=false limit 1"
        )
    ).scalar_one()
    bde_manager_role_id = conn.execute(
        sa.text(
            "select fld_role_id from tbl_roles_access where fld_role_name='BDE Manager' and fld_is_deleted=false limit 1"
        )
    ).scalar_one()

    dept_mgmt = _get_dept_id(conn, "Management")
    dept_hr = _get_dept_id(conn, "HR")
    dept_eng = _get_dept_id(conn, "Engineering") if conn.execute(sa.text("select count(1) from tbl_departments where fld_department_name='Engineering'")).scalar() else dept_mgmt
    city_id = _get_city_id(conn)

    # Keep required accounts (update to consistent mobile formatting).
    _ensure_user(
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
    _ensure_user(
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
    _ensure_user(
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
    _ensure_user(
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

    # Add curated sample users to bring total seeded users to 15.
    curated = [
        ("EMP-1101", "aarav.sharma@ats.com", "Aarav", "Sharma", manager_role_id, dept_eng, "+919911000101"),
        ("EMP-1102", "ananya.iyer@ats.com", "Ananya", "Iyer", hr_manager_role_id, dept_hr, "+919911000102"),
        ("EMP-1103", "vihaan.patel@ats.com", "Vihaan", "Patel", manager_role_id, dept_eng, "+919911000103"),
        ("EMP-1104", "isha.reddy@ats.com", "Isha", "Reddy", manager_role_id, dept_mgmt, "+919911000104"),
        ("EMP-1105", "aditya.nair@ats.com", "Aditya", "Nair", manager_role_id, dept_eng, "+919911000105"),
        ("EMP-1106", "meera.singh@ats.com", "Meera", "Singh", hr_manager_role_id, dept_hr, "+919911000106"),
        ("EMP-1107", "arjun.menon@ats.com", "Arjun", "Menon", bde_manager_role_id, dept_mgmt, "+919911000107"),
        ("EMP-1108", "kavya.jain@ats.com", "Kavya", "Jain", manager_role_id, dept_eng, "+919911000108"),
        ("EMP-1109", "rahul.verma@ats.com", "Rahul", "Verma", manager_role_id, dept_mgmt, "+919911000109"),
        ("EMP-1110", "priya.kapoor@ats.com", "Priya", "Kapoor", hr_manager_role_id, dept_hr, "+919911000110"),
        ("EMP-1111", "rohan.gupta@ats.com", "Rohan", "Gupta", manager_role_id, dept_eng, "+919911000111"),
    ]
    for emp, email, fn, ln, role_id, dept_id, mobile in curated:
        _ensure_user(
            conn,
            employee_id=emp,
            email=email,
            password="Password1!",
            firstname=fn,
            lastname=ln,
            role_id=role_id,
            department_id=dept_id,
            city_id=city_id,
            mobile=mobile,
        )


def downgrade() -> None:
    # Best-effort removal of the curated set by domain emails.
    conn = op.get_bind()
    emails = [
        "aarav.sharma@ats.com",
        "ananya.iyer@ats.com",
        "vihaan.patel@ats.com",
        "isha.reddy@ats.com",
        "aditya.nair@ats.com",
        "meera.singh@ats.com",
        "arjun.menon@ats.com",
        "kavya.jain@ats.com",
        "rahul.verma@ats.com",
        "priya.kapoor@ats.com",
        "rohan.gupta@ats.com",
    ]
    conn.execute(sa.text("delete from tbl_users where fld_email = any(:emails)"), {"emails": emails})

