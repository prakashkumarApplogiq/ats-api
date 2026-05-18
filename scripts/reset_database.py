from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import inspect, text
from sqlalchemy.engine.url import make_url
from sqlalchemy.orm import Session
from sqlalchemy.sql.compiler import IdentifierPreparer


REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.features.auth.service import hash_password
from app.features.settings.models import GlobalPipelineStage
from app.features.users.models import City, Department, RoleAccess, UserAccount
from app.shared.db import SessionLocal, engine


ADMIN_EMAIL = "admin@hireq.com"
ADMIN_PASSWORD = "admin@123"

REQUIRED_TABLES = {
    "tbl_users",
    "tbl_roles_access",
    "tbl_departments",
    "tbl_cities",
}

PRESERVE_TABLES = {
    "tbl_system_settings",
    "tbl_task_workflow_rules",
}

METADATA_TABLES = {
    "alembic_version",
    "tbl_alembic_version",
}

TRUNCATE_TABLES = [
    "tbl_audit_logs",
    "tbl_candidate_documents",
    "tbl_candidate_education",
    "tbl_candidate_experience",
    "tbl_candidate_skills",
    "tbl_candidates",
    "tbl_cities",
    "tbl_companies",
    "tbl_company_agreements",
    "tbl_company_contacts",
    "tbl_company_documents",
    "tbl_company_notes",
    "tbl_departments",
    "tbl_hr_onboarding",
    "tbl_hr_offboarding",
    "tbl_industries",
    "tbl_interview_level_feedback",
    "tbl_interviews",
    "tbl_job_activity",
    "tbl_job_documents",
    "tbl_job_notes",
    "tbl_job_stages",
    "tbl_jobs",
    "tbl_password_history",
    "tbl_pipeline_stages",
    "tbl_requisition_approval_steps",
    "tbl_requisitions",
    "tbl_roles_access",
    "tbl_saved_searches",
    "tbl_tasks",
    "tbl_user_job_access",
    "tbl_users",
    "tbl_users_login_history",
]

DEFAULT_PIPELINE_STAGES = [
    ("Sourced", 1, True, "violet"),
    ("Screened", 2, True, "blue"),
    ("In Progress", 3, False, "sky"),
    ("Hold", 4, False, "amber"),
    ("Offered", 5, False, "fuchsia"),
    ("Onboarded", 6, True, "emerald"),
    ("Drop", 7, False, "rose"),
]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _redacted_database_url() -> str:
    return str(make_url(str(engine.url)).render_as_string(hide_password=True))


def _quote(preparer: IdentifierPreparer, name: str) -> str:
    return preparer.quote(name)


def _existing_tables() -> list[str]:
    return sorted(inspect(engine).get_table_names())


def _ensure_required_tables_exist(tables: set[str]) -> None:
    missing = sorted(REQUIRED_TABLES - tables)
    if missing:
        raise RuntimeError(
            "Required tables are missing. Run Alembic migrations first. Missing: "
            + ", ".join(missing)
        )


def _wipe_tables(db, tables_to_wipe: list[str]) -> None:
    if not tables_to_wipe:
        return

    dialect = engine.dialect.name
    preparer = engine.dialect.identifier_preparer
    quoted_tables = ", ".join(_quote(preparer, table) for table in tables_to_wipe)

    if dialect == "postgresql":
        db.execute(text(f"TRUNCATE TABLE {quoted_tables} RESTART IDENTITY CASCADE"))
        return

    if dialect == "sqlite":
        db.execute(text("PRAGMA foreign_keys=OFF"))
        try:
            for table in tables_to_wipe:
                db.execute(text(f"DELETE FROM {_quote(preparer, table)}"))
            sqlite_tables = set(_existing_tables())
            if "sqlite_sequence" in sqlite_tables:
                for table in tables_to_wipe:
                    db.execute(
                        text("DELETE FROM sqlite_sequence WHERE name = :table_name"),
                        {"table_name": table},
                    )
        finally:
            db.execute(text("PRAGMA foreign_keys=ON"))
        return

    for table in tables_to_wipe:
        db.execute(text(f"DELETE FROM {_quote(preparer, table)}"))


def _ensure_admin_role(db: Session) -> RoleAccess:
    role = (
        db.query(RoleAccess)
        .filter(RoleAccess.fld_role_name == "Admin")
        .order_by(RoleAccess.fld_created_at.asc())
        .first()
    )
    if role:
        role.fld_is_active = True
        role.fld_is_deleted = False
        role.fld_updated_at = _now()
        return role

    role = RoleAccess(
        fld_role_id=uuid4(),
        fld_role_name="Admin",
        fld_description="System administrator",
        fld_permissions={},
        fld_is_active=True,
        fld_is_deleted=False,
        fld_created_at=_now(),
        fld_updated_at=_now(),
    )
    db.add(role)
    db.flush()
    return role


def _ensure_department(db: Session) -> Department:
    dept = (
        db.query(Department)
        .filter(Department.fld_is_deleted.is_(False))
        .order_by(Department.fld_created_at.asc())
        .first()
    )
    if dept:
        dept.fld_is_active = True
        dept.fld_updated_at = _now()
        return dept

    dept = Department(
        fld_department_id=uuid4(),
        fld_department_name="Administration",
        fld_is_active=True,
        fld_is_deleted=False,
        fld_created_at=_now(),
        fld_updated_at=_now(),
    )
    db.add(dept)
    db.flush()
    return dept


def _ensure_city(db: Session) -> City:
    city = (
        db.query(City)
        .filter(City.fld_is_deleted.is_(False))
        .order_by(City.fld_created_at.asc())
        .first()
    )
    if city:
        city.fld_is_active = True
        city.fld_updated_at = _now()
        return city

    city = City(
        fld_city_id=uuid4(),
        fld_city_name="Bengaluru",
        fld_state="Karnataka",
        fld_country="India",
        fld_is_active=True,
        fld_is_deleted=False,
        fld_created_at=_now(),
        fld_updated_at=_now(),
    )
    db.add(city)
    db.flush()
    return city


def _create_admin_user(db: Session) -> UserAccount:
    role = _ensure_admin_role(db)
    dept = _ensure_department(db)
    city = _ensure_city(db)

    db.query(UserAccount).delete(synchronize_session=False)
    admin = UserAccount(
        fld_id=uuid4(),
        fld_employee_id="EMP-0001",
        fld_email=ADMIN_EMAIL,
        fld_password_hash=hash_password(ADMIN_PASSWORD),
        fld_password_hint=None,
        fld_profile_picture=None,
        fld_firstname="System",
        fld_lastname="Administrator",
        fld_role_id=role.fld_role_id,
        fld_department_id=dept.fld_department_id,
        fld_mobile="+910000000000",
        fld_address=None,
        fld_city_id=city.fld_city_id,
        fld_manager_id=None,
        fld_is_active=True,
        fld_failed_login_attempts=0,
        fld_lockout_until=None,
        fld_is_deleted=False,
        fld_last_login_at=None,
        fld_created_at=_now(),
        fld_updated_at=_now(),
    )
    db.add(admin)
    db.flush()

    admin_count = db.query(UserAccount).count()
    if admin_count != 1:
        raise RuntimeError(f"Admin seed failed: expected exactly 1 user, found {admin_count}.")
    return admin


def _seed_pipeline_stages(db: Session) -> None:
    db.query(GlobalPipelineStage).delete(synchronize_session=False)
    for name, order, mandatory, color in DEFAULT_PIPELINE_STAGES:
        db.add(
            GlobalPipelineStage(
                fld_id=uuid4(),
                fld_stage_name=name,
                fld_stage_order=order,
                fld_is_mandatory=mandatory,
                fld_color=color,
                fld_created_at=_now(),
            )
        )
    db.flush()


def main() -> int:
    tables = set(_existing_tables())
    _ensure_required_tables_exist(tables)

    workflow_rules_exists = "tbl_task_workflow_rules" in tables
    preserved_tables = sorted((PRESERVE_TABLES | METADATA_TABLES) & tables)
    missing_truncate_tables = [table for table in TRUNCATE_TABLES if table not in tables]
    tables_to_wipe = [table for table in TRUNCATE_TABLES if table in tables]

    db = SessionLocal()
    try:
        print("Database reset target:")
        print(f"  url={_redacted_database_url()}")
        print("Preserved tables:")
        for table in preserved_tables:
            print(f"  - {table}")
        print(f"tbl_task_workflow_rules exists: {'yes' if workflow_rules_exists else 'no'}")
        if missing_truncate_tables:
            print("Listed truncate tables missing in this database:")
            for table in missing_truncate_tables:
                print(f"  - {table}")
        print("Tables to wipe:")
        for table in tables_to_wipe:
            print(f"  - {table}")

        _wipe_tables(db, tables_to_wipe)
        admin = _create_admin_user(db)
        if "tbl_pipeline_stages" in tables:
            _seed_pipeline_stages(db)
        db.commit()

        print("Database reset completed successfully.")
        print(f"Created admin user: {admin.fld_email}")
        print("Seeded pipeline stages:")
        for name, *_ in DEFAULT_PIPELINE_STAGES:
            print(f"  - {name}")
        print("Password: admin@123")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
