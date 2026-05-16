from __future__ import annotations

import os
import sys

from sqlalchemy import inspect, text

# Allow running as a plain script from repo root on Windows.
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.shared.db import engine


def main() -> None:
    insp = inspect(engine)
    tables = sorted(insp.get_table_names())
    print("tables:", tables)

    with engine.connect() as c:
        depts = c.execute(
            text(
                "select fld_department_name from tbl_departments where fld_is_deleted = false order by 1"
            )
        ).fetchall()
        roles = c.execute(
            text("select fld_role_name from tbl_roles_access where fld_is_deleted = false order by 1")
        ).fetchall()
        cities = c.execute(
            text("select fld_city_name from tbl_cities where fld_is_deleted = false order by 1")
        ).fetchall()

    print("departments:", [r[0] for r in depts])
    print("roles:", [r[0] for r in roles])
    print("cities:", [r[0] for r in cities])


if __name__ == "__main__":
    main()

