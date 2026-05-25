#!/usr/bin/env python3
"""Drop unused ATS tables from the configured database."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.core.config import settings

DROP_SQL = REPO_ROOT.parent / "data-base" / "drop-unused-tables.sql"

CHECK_TABLES = [
    "tbl_talent_pool_members",
    "tbl_talent_pools",
    "tbl_job_tag_mapping",
    "tbl_job_tags",
    "tbl_offer_letters",
    "tbl_offer_templates",
    "tbl_feedback_share_links",
    "tbl_requisition_approval_steps",
    "tbl_interview_level_feedback",
    "tbl_task_workflow_rules",
    "tbl_user_job_access",
    "tbl_candidate_activity",
    "tbl_candidate_communications",
    "tbl_candidate_job_mapping",
    "tbl_candidate_merge_audit",
    "tbl_candidate_notes",
    "tbl_candidate_users",
    "tbl_flowmingo_events",
    "tbl_company_notes",
]


def main() -> int:
    url = os.getenv("DATABASE_URL") or os.getenv("ATS_DATABASE_URL") or settings.database_url
    if not DROP_SQL.is_file():
        print(f"Missing {DROP_SQL}", file=sys.stderr)
        return 1

    statements = [
        line.strip()
        for line in DROP_SQL.read_text().splitlines()
        if line.strip().upper().startswith("DROP TABLE")
    ]

    engine = create_engine(url)
    print(f"Target: {engine.url.render_as_string(hide_password=True)}")

    with engine.begin() as conn:
        for stmt in statements:
            name = stmt.split("EXISTS")[1].strip().split()[0] if "EXISTS" in stmt else stmt
            print(f"  DROP {name} ...")
            conn.execute(text(stmt))

    with engine.connect() as conn:
        remaining = [
            r[0]
            for r in conn.execute(
                text(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public' "
                    "AND tablename = ANY(:names)"
                ),
                {"names": CHECK_TABLES},
            ).fetchall()
        ]

    print(f"Dropped {len(statements)} table(s) (if they existed).")
    if remaining:
        print("Still in database:", ", ".join(sorted(remaining)))
    else:
        print("All listed unused tables are gone. tbl_company_notes kept by design (not in DROP script).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
