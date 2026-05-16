from __future__ import annotations

"""
Cleanup script for removing test/demo users created by automated tests.

This performs a *soft delete* (fld_is_deleted=True, fld_is_active=False) so it
matches the app's normal delete behavior.

Run:
  cd E:\\ATS-Application\\Source\\ats-api
  venv\\Scripts\\python.exe scripts\\cleanup_test_users.py
"""

import os
import sys
from datetime import datetime, timezone

from sqlalchemy import or_

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.features.users.models import RoleAccess, UserAccount
from app.shared.db import SessionLocal


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def main() -> int:
    db = SessionLocal()
    try:
        # Users created by tests in this repo (historical + current).
        # Keep it tight to avoid deleting real data.
        q = db.query(UserAccount).filter(
            UserAccount.fld_is_deleted.is_(False),
            or_(
                UserAccount.fld_firstname.ilike("SortDesc-%"),
                UserAccount.fld_email.ilike("unit.test.user@example.com"),
                UserAccount.fld_email.ilike("unit.test.user@ats.local"),
                UserAccount.fld_email.ilike("sortdesc-%@example.com"),
                UserAccount.fld_email.ilike("%-a-%@example.com"),
                UserAccount.fld_email.ilike("%-b-%@example.com"),
            ),
        )
        users = q.all()

        now = _utcnow()
        for u in users:
            u.fld_is_deleted = True
            u.fld_is_active = False
            u.fld_updated_at = now

        # TempRole created by tests (safe to remove only if unused by active users).
        temp_role = (
            db.query(RoleAccess)
            .filter(RoleAccess.fld_is_deleted.is_(False), RoleAccess.fld_role_name == "TempRole")
            .first()
        )
        if temp_role:
            in_use = (
                db.query(UserAccount)
                .filter(
                    UserAccount.fld_is_deleted.is_(False),
                    UserAccount.fld_role_id == temp_role.fld_role_id,
                )
                .count()
            )
            if in_use == 0:
                temp_role.fld_is_deleted = True
                temp_role.fld_is_active = False
                temp_role.fld_updated_at = now

        db.commit()
        print(f"Soft-deleted users: {len(users)}")
        if temp_role:
            print("TempRole deleted:", "yes" if temp_role.fld_is_deleted else "no (still in use)")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())

