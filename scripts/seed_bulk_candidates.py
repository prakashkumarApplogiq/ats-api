"""
Insert synthetic candidates for load testing.

Usage (from ats-api directory):
  venv\\Scripts\\python.exe scripts/seed_bulk_candidates.py 500
"""
from __future__ import annotations

import random
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.features.candidates.models import Candidate, CandidateSkill  # noqa: E402
from app.shared.db import SessionLocal  # noqa: E402

SKILLS = ["Python", "JavaScript", "React", "Node.js", "SQL", "AWS", "Docker", "Django", "FastAPI"]
CITIES = ["Chennai", "Bengaluru", "Hyderabad", "Pune", "Mumbai", "Delhi", "Kochi"]


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    db = SessionLocal()
    now = datetime.now(timezone.utc)
    try:
        for i in range(n):
            cid = uuid.uuid4()
            c = Candidate(
                fld_id=cid,
                fld_first_name=f"Load{i}",
                fld_last_name="User",
                fld_email=f"load{i}_{cid.hex[:8]}@example.com",
                fld_phone=f"+919{random.randint(100000000, 999999999)}",
                fld_total_experience=random.uniform(0.5, 15),
                fld_current_company=random.choice(["Acme", "Globex", "Initech", "Umbrella"]),
                fld_current_designation=random.choice(["Developer", "Engineer", "Consultant", "Lead"]),
                fld_notice_period=random.choice([0, 15, 30, 60, 90]),
                fld_current_location=random.choice(CITIES),
                fld_status="Sourced",
                fld_is_deleted=False,
                fld_created_at=now,
                fld_updated_at=now,
            )
            db.add(c)
            for sn in random.sample(SKILLS, k=random.randint(2, 4)):
                db.add(
                    CandidateSkill(
                        fld_id=uuid.uuid4(),
                        fld_candidate_id=cid,
                        fld_skill_name=sn,
                        fld_experience_years=random.uniform(0.5, 8),
                        fld_proficiency="Intermediate",
                        fld_is_deleted=False,
                        fld_created_at=now,
                        fld_updated_at=now,
                    )
                )
            if (i + 1) % 100 == 0:
                db.commit()
        db.commit()
        print(f"Inserted {n} candidates with skills.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
