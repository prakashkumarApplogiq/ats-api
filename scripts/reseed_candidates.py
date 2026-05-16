from __future__ import annotations

"""
Hard-reset candidate data and reseed 15 India-based IT/ITES candidates.

Run:
  cd E:\\ATS-Application\\Source\\ats-api
  venv\\Scripts\\python.exe scripts\\reseed_candidates.py
"""

import os
import sys
import uuid
from datetime import date, datetime, timezone, timedelta
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.features.candidates.models import (  # noqa: E402
    Candidate,
    CandidateDocument,
    CandidateEducation,
    CandidateExperience,
    CandidateSkill,
)
from app.shared.db import SessionLocal  # noqa: E402


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _slug(text: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in text).strip("-")


SAMPLE_CANDIDATES = [
    ("Aarav", "Sharma", "Bengaluru", "Backend Engineer", 7.0, 1800000, 2300000, ["Python", "FastAPI", "PostgreSQL"]),
    ("Ishita", "Verma", "Mumbai", "Frontend Engineer", 5.0, 1400000, 1800000, ["React", "TypeScript", "Redux"]),
    ("Rohan", "Mehta", "Hyderabad", "Full Stack Engineer", 6.5, 1650000, 2100000, ["Node.js", "React", "MongoDB"]),
    ("Priya", "Nair", "Chennai", "QA Automation Engineer", 4.5, 1100000, 1450000, ["Selenium", "Cypress", "Pytest"]),
    ("Karthik", "Reddy", "Pune", "DevOps Engineer", 8.0, 2100000, 2600000, ["AWS", "Docker", "Kubernetes"]),
    ("Neha", "Gupta", "Gurugram", "Data Analyst", 4.0, 950000, 1300000, ["SQL", "Power BI", "Python"]),
    ("Vikram", "Singh", "Noida", "Technical Support Lead", 9.0, 1200000, 1600000, ["ITIL", "ServiceNow", "Incident Management"]),
    ("Ananya", "Iyer", "Kolkata", "Business Analyst", 5.5, 1350000, 1750000, ["BRD", "Jira", "Stakeholder Management"]),
    ("Aditya", "Kulkarni", "Ahmedabad", "Cloud Engineer", 6.0, 1700000, 2200000, ["Azure", "Terraform", "Linux"]),
    ("Sneha", "Patel", "Jaipur", "UI UX Designer", 4.2, 1000000, 1400000, ["Figma", "Design Systems", "User Research"]),
    ("Rahul", "Bose", "Kochi", "Network Engineer", 7.5, 1250000, 1650000, ["Cisco", "Routing", "Firewall"]),
    ("Pooja", "Mishra", "Lucknow", "Recruitment Specialist", 5.0, 800000, 1100000, ["Talent Sourcing", "ATS", "Screening"]),
    ("Sanjay", "Das", "Indore", "Application Support Engineer", 6.8, 1150000, 1500000, ["L2 Support", "SQL", "Monitoring"]),
    ("Meera", "Joshi", "Visakhapatnam", "Data Engineer", 5.8, 1600000, 2050000, ["Airflow", "Spark", "ETL"]),
    ("Nikhil", "Arora", "Delhi", "Cybersecurity Analyst", 6.3, 1750000, 2250000, ["SIEM", "SOC", "Vulnerability Management"]),
    ("Kavya", "Menon", "Coimbatore", "QA Engineer", 3.8, 900000, 1250000, ["Playwright", "Test Design", "API Testing"]),
    ("Manish", "Rao", "Bengaluru", "Technical Architect", 10.2, 2800000, 3500000, ["Microservices", "System Design", "AWS"]),
    ("Divya", "Bhat", "Mysuru", "Support Engineer", 4.7, 950000, 1300000, ["Incident Management", "Monitoring", "SQL"]),
    ("Harish", "Pillai", "Trivandrum", "Data Analyst", 5.1, 1200000, 1550000, ["SQL", "Power BI", "Python"]),
    ("Lakshmi", "Krishnan", "Chennai", "HR Operations Specialist", 6.0, 850000, 1150000, ["HRMS", "Payroll", "Compliance"]),
]


def main() -> int:
    db = SessionLocal()
    try:
        # Hard delete child tables first, then parent candidates.
        deleted_docs = db.query(CandidateDocument).delete(synchronize_session=False)
        deleted_skills = db.query(CandidateSkill).delete(synchronize_session=False)
        deleted_exp = db.query(CandidateExperience).delete(synchronize_session=False)
        deleted_edu = db.query(CandidateEducation).delete(synchronize_session=False)
        deleted_cands = db.query(Candidate).delete(synchronize_session=False)
        db.commit()

        uploads_root = Path(os.getcwd()) / "uploads" / "candidates"
        resumes_root = Path(os.getcwd()) / "uploads" / "candidate-resumes"
        uploads_root.mkdir(parents=True, exist_ok=True)
        resumes_root.mkdir(parents=True, exist_ok=True)

        now = _now()
        for idx, (first, last, city, role, exp, ctc, exp_ctc, skills) in enumerate(SAMPLE_CANDIDATES, start=1):
            cid = uuid.uuid4()
            email = f"{first.lower()}.{last.lower()}@example.in"
            phone = f"+91{9000000000 + idx:010d}"
            candidate = Candidate(
                fld_id=cid,
                fld_candidate_code=f"CA{idx:04d}",
                fld_first_name=first,
                fld_last_name=last,
                fld_email=email,
                fld_phone=phone,
                fld_linkedin_url=f"https://linkedin.com/in/{_slug(first + '-' + last)}",
                fld_github_url=f"https://github.com/{_slug(first + last)}",
                fld_total_experience=exp,
                fld_current_company=f"{city} Tech Services Pvt Ltd",
                fld_current_designation=role,
                fld_current_ctc=ctc,
                fld_expected_ctc=exp_ctc,
                fld_notice_period=60,
                fld_current_location=city,
                fld_preferred_location=city,
                fld_work_authorization="India",
                fld_summary=(
                    f"{first} {last} is an IT/ITES professional with {exp:.1f} years of experience in {role.lower()} roles. "
                    f"The candidate has worked in service-driven environments supporting enterprise and mid-market clients, "
                    f"with strong execution in delivery quality, cross-team collaboration, and customer communication. "
                    f"Core skills include {', '.join(skills)}. Based in {city}, the profile is suitable for high-ownership "
                    f"technology service engagements."
                ),
                fld_status="Sourced",
                fld_source="LinkedIn",
                fld_is_deleted=False,
                fld_created_at=now - timedelta(days=idx),
                fld_updated_at=now - timedelta(days=idx),
            )
            db.add(candidate)
            db.flush()

            photo_dir = uploads_root / str(cid)
            photo_dir.mkdir(parents=True, exist_ok=True)
            photo_path = photo_dir / "profile.svg"
            initials = f"{first[0]}{last[0]}".upper()
            photo_svg = (
                "<svg xmlns='http://www.w3.org/2000/svg' width='256' height='256'>"
                "<rect width='100%' height='100%' fill='#6d28d9'/>"
                f"<text x='50%' y='54%' text-anchor='middle' fill='white' "
                "font-size='96' font-family='Arial' dominant-baseline='middle'>"
                f"{initials}</text></svg>"
            )
            photo_path.write_text(photo_svg, encoding="utf-8")
            candidate.fld_profile_image = f"/uploads/candidates/{cid}/profile.svg"

            resume_name = f"{cid}_seed_resume.txt"
            resume_path = resumes_root / resume_name
            resume_text = (
                f"{first} {last}\n"
                f"Email: {email}\nPhone: {phone}\n"
                f"Current Role: {role}\nLocation: {city}\n\n"
                "Summary\n"
                f"{first} has extensive experience delivering IT services in fast-paced environments.\n\n"
                "Skills\n"
                + ", ".join(skills)
                + "\n\nExperience\n"
                f"{role} - {city} Tech Services Pvt Ltd - 2019 to Present\n\nEducation\n"
                "B.Tech in Computer Science - 2017\n"
            )
            resume_path.write_text(resume_text, encoding="utf-8")
            db.add(
                CandidateDocument(
                    fld_id=uuid.uuid4(),
                    fld_candidate_id=cid,
                    fld_document_type="Resume",
                    fld_file_url=str(resume_path),
                    fld_version=1,
                    fld_is_deleted=False,
                    fld_created_at=now - timedelta(days=idx),
                    fld_updated_at=now - timedelta(days=idx),
                )
            )

            for skill in skills:
                db.add(
                    CandidateSkill(
                        fld_id=uuid.uuid4(),
                        fld_candidate_id=cid,
                        fld_skill_name=skill,
                        fld_experience_years=max(1.0, exp - 1.0),
                        fld_proficiency="Advanced" if exp >= 6 else "Intermediate",
                        fld_is_deleted=False,
                        fld_created_at=now - timedelta(days=idx),
                        fld_updated_at=now - timedelta(days=idx),
                    )
                )

            db.add(
                CandidateExperience(
                    fld_id=uuid.uuid4(),
                    fld_candidate_id=cid,
                    fld_company_name=f"{city} Tech Services Pvt Ltd",
                    fld_designation=role,
                    fld_start_date=date(2019, 1, 1),
                    fld_end_date=None,
                    fld_responsibilities="Delivered IT/ITES services, coordinated with client teams, and maintained SLA targets.",
                    fld_is_deleted=False,
                    fld_created_at=now - timedelta(days=idx),
                    fld_updated_at=now - timedelta(days=idx),
                )
            )
            db.add(
                CandidateEducation(
                    fld_id=uuid.uuid4(),
                    fld_candidate_id=cid,
                    fld_degree="B.Tech / B.E.",
                    fld_institution=f"{city} Institute of Technology",
                    fld_year_of_passing=2017,
                    fld_is_deleted=False,
                    fld_created_at=now - timedelta(days=idx),
                    fld_updated_at=now - timedelta(days=idx),
                )
            )

        db.commit()
        print(
            "Candidate reseed complete. "
            f"Deleted -> candidates:{deleted_cands}, documents:{deleted_docs}, skills:{deleted_skills}, "
            f"experience:{deleted_exp}, education:{deleted_edu}. Inserted -> {len(SAMPLE_CANDIDATES)} candidates."
        )
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
