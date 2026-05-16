from __future__ import annotations

import os
import sys

from sqlalchemy import text

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.shared.db import engine  # noqa: E402
from app.features.auth.service import verify_password  # noqa: E402


def main() -> None:
    with engine.connect() as c:
        roles = c.execute(
            text("select fld_role_name from tbl_roles_access where fld_is_deleted=false order by 1")
        ).fetchall()
        user_count = c.execute(text("select count(1) from tbl_users where fld_is_deleted=false")).scalar()
        login_count = c.execute(
            text("select count(1) from tbl_users_login_history where fld_is_deleted=false")
        ).scalar()
        pwd_hist_count = c.execute(
            text("select count(1) from tbl_password_history where fld_is_deleted=false")
        ).scalar()
        named = c.execute(
            text(
                """
                select fld_email, fld_firstname, fld_lastname
                from tbl_users
                where fld_email in ('manoj.kumar@ats.com','soorya@ats.com','nivetha@ats.com','sudhakar@ats.com')
                  and fld_is_deleted=false
                order by fld_email
                """
            )
        ).fetchall()
        manoj = c.execute(
            text(
                """
                select fld_email, fld_password_hash, fld_is_active, fld_is_deleted, fld_failed_login_attempts, fld_lockout_until
                from tbl_users
                where fld_email='manoj.kumar@ats.com'
                """
            )
        ).fetchone()

    print("roles:", [r[0] for r in roles])
    print("user_count:", int(user_count or 0))
    print("login_history_count:", int(login_count or 0))
    print("password_history_count:", int(pwd_hist_count or 0))
    print("named_users:", [(r[0], r[1], r[2]) for r in named])
    if manoj:
        ok = verify_password("manoj@2026", manoj[1])
        print(
            "manoj_check:",
            {
                "email": manoj[0],
                "active": bool(manoj[2]),
                "deleted": bool(manoj[3]),
                "failed_login_attempts": int(manoj[4] or 0),
                "lockout_until": str(manoj[5]) if manoj[5] else None,
                "password_ok": bool(ok),
                "hash_prefix": (manoj[1] or "")[:7],
            },
        )


if __name__ == "__main__":
    main()

