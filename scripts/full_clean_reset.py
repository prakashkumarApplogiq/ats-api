from __future__ import annotations

import os
import sys
from datetime import date, datetime, timezone

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.features.audit.models import AuditLog
from app.features.auth.service import hash_password
from app.features.candidates.models import (
    Candidate,
    CandidateDocument,
    CandidateEducation,
    CandidateExperience,
    CandidateSkill,
)
from app.features.candidates.schemas import (
    CandidateCreate,
    CandidateEducationIn,
    CandidateExperienceIn,
    CandidateSkillIn,
)
from app.features.candidates.service import CandidateService
from app.features.companies.models import (
    Company,
    CompanyActivity,
    CompanyAgreement,
    CompanyContact,
    CompanyDocument,
    CompanyNote,
)
from app.features.companies.schemas import CompanyCreate
from app.features.companies.service import CompanyService
from app.features.hr.models import OffboardingRecord, OnboardingRecord
from app.features.interviews.models import Interview
from app.features.jobs.models import (
    CandidateSubmission,
    Job,
    JobActivity,
    JobDocument,
    JobNote,
    JobStage,
    JobTag,
    JobTagMapping,
)
from app.features.jobs.schemas import JobCreate
from app.features.jobs.service import JobService
from app.features.requisitions.models import Requisition
from app.features.requisitions.service import RequisitionService
from app.features.saved_searches.models import SavedSearch
from app.features.talent_pools.models import TalentPool, TalentPoolMember
from app.features.tasks.models import Task
from app.features.users.models import (
    City,
    Department,
    PasswordHistory,
    PasswordResetOTP,
    RoleAccess,
    UserAccount,
    UserLoginHistory,
)
from app.shared.db import SessionLocal


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _wipe_all(db: Session) -> None:
    # Child/dependent tables first.
    db.query(TalentPoolMember).delete(synchronize_session=False)
    db.query(TalentPool).delete(synchronize_session=False)
    db.query(SavedSearch).delete(synchronize_session=False)
    db.query(JobTagMapping).delete(synchronize_session=False)
    db.query(JobTag).delete(synchronize_session=False)
    db.query(CandidateSubmission).delete(synchronize_session=False)
    db.query(JobActivity).delete(synchronize_session=False)
    db.query(JobNote).delete(synchronize_session=False)
    db.query(JobDocument).delete(synchronize_session=False)
    db.query(JobStage).delete(synchronize_session=False)
    db.query(Task).delete(synchronize_session=False)
    db.query(Interview).delete(synchronize_session=False)
    db.query(Job).delete(synchronize_session=False)

    db.query(CandidateDocument).delete(synchronize_session=False)
    db.query(CandidateSkill).delete(synchronize_session=False)
    db.query(CandidateExperience).delete(synchronize_session=False)
    db.query(CandidateEducation).delete(synchronize_session=False)
    db.query(Candidate).delete(synchronize_session=False)

    db.query(CompanyActivity).delete(synchronize_session=False)
    db.query(CompanyNote).delete(synchronize_session=False)
    db.query(CompanyAgreement).delete(synchronize_session=False)
    db.query(CompanyDocument).delete(synchronize_session=False)
    db.query(CompanyContact).delete(synchronize_session=False)

    db.query(OffboardingRecord).delete(synchronize_session=False)
    db.query(OnboardingRecord).delete(synchronize_session=False)
    db.query(AuditLog).delete(synchronize_session=False)

    db.query(Requisition).delete(synchronize_session=False)
    db.query(Company).delete(synchronize_session=False)

    db.query(PasswordResetOTP).delete(synchronize_session=False)
    db.query(UserLoginHistory).delete(synchronize_session=False)
    db.query(PasswordHistory).delete(synchronize_session=False)
    db.query(UserAccount).delete(synchronize_session=False)
    db.commit()


def _seed_users(db: Session) -> list[UserAccount]:
    role_map = {r.fld_role_name: r for r in db.query(RoleAccess).filter(RoleAccess.fld_is_deleted.is_(False)).all()}
    dept = db.query(Department).filter(Department.fld_is_deleted.is_(False)).order_by(Department.fld_created_at.asc()).first()
    city = db.query(City).filter(City.fld_is_deleted.is_(False)).order_by(City.fld_created_at.asc()).first()
    if not dept or not city:
        raise RuntimeError("Missing master data (departments/cities).")
    admin_role = role_map.get("Admin")
    recruiter_role = role_map.get("Recruiter")
    manager_role = role_map.get("Manager")
    if not admin_role or not recruiter_role or not manager_role:
        raise RuntimeError("Missing required roles (Admin/Recruiter/Manager).")

    seed_users = [
        ("EMP-0001", "manoj.kumar@ats.com", "Manoj", "Kumar", admin_role.fld_role_id),
        ("EMP-0002", "nivedita.sharma@ats.com", "Nivedita", "Sharma", recruiter_role.fld_role_id),
        ("EMP-0003", "rahul.menon@ats.com", "Rahul", "Menon", manager_role.fld_role_id),
        ("EMP-0004", "priya.nair@ats.com", "Priya", "Nair", recruiter_role.fld_role_id),
        ("EMP-0005", "arjun.reddy@ats.com", "Arjun", "Reddy", recruiter_role.fld_role_id),
        ("EMP-0006", "kavya.iyer@ats.com", "Kavya", "Iyer", manager_role.fld_role_id),
        ("EMP-0007", "sanjay.das@ats.com", "Sanjay", "Das", recruiter_role.fld_role_id),
        ("EMP-0008", "meera.patel@ats.com", "Meera", "Patel", recruiter_role.fld_role_id),
        ("EMP-0009", "vignesh.ram@ats.com", "Vignesh", "Ram", manager_role.fld_role_id),
        ("EMP-0010", "ananya.bose@ats.com", "Ananya", "Bose", recruiter_role.fld_role_id),
        ("EMP-0011", "harish.k@ats.com", "Harish", "Krishnan", recruiter_role.fld_role_id),
        ("EMP-0012", "lakshmi.r@ats.com", "Lakshmi", "Ravi", manager_role.fld_role_id),
        ("EMP-0013", "pooja.m@ats.com", "Pooja", "Mishra", recruiter_role.fld_role_id),
        ("EMP-0014", "vikram.s@ats.com", "Vikram", "Singh", recruiter_role.fld_role_id),
        ("EMP-0015", "divya.j@ats.com", "Divya", "Joshi", manager_role.fld_role_id),
    ]

    now = _now()
    for idx, (emp_id, email, first, last, role_id) in enumerate(seed_users, start=1):
        db.add(
            UserAccount(
                fld_employee_id=emp_id,
                fld_email=email,
                fld_password_hash=hash_password("Password1!"),
                fld_firstname=first,
                fld_lastname=last,
                fld_role_id=role_id,
                fld_department_id=dept.fld_department_id,
                fld_mobile=f"+919600000{idx:03d}",
                fld_city_id=city.fld_city_id,
                fld_is_active=True,
                fld_failed_login_attempts=0,
                fld_lockout_until=None,
                fld_is_deleted=False,
                fld_last_login_at=None,
                fld_created_at=now,
                fld_updated_at=now,
            )
        )
    db.commit()
    return db.query(UserAccount).filter(UserAccount.fld_is_deleted.is_(False)).order_by(UserAccount.fld_created_at.asc()).all()


def _seed_companies(db: Session, count: int = 8) -> list[Company]:
    svc = CompanyService(db)
    cities = ["Bengaluru", "Hyderabad", "Chennai", "Pune", "Mumbai", "Delhi", "Noida", "Kolkata"]
    industries = [
        "IT Services",
        "Product Engineering",
        "FinTech",
        "Healthcare IT",
        "EdTech",
        "SaaS",
        "Telecom",
        "Consulting",
    ]
    company_names = [
        "Asterix Technologies Pvt Ltd",
        "BluePeak Digital Solutions",
        "CloudNova Systems",
        "DataSphere Analytics",
        "Evergreen Infotech Services",
        "FutureGrid Software Labs",
        "Helix Enterprise Platforms",
        "Innotech Global Services",
    ]
    for idx in range(count):
        body = CompanyCreate(
            fld_company_name=company_names[idx],
            fld_display_name=company_names[idx].split()[0],
            fld_email=f"contact{idx + 1}@{company_names[idx].split()[0].lower()}.com",
            fld_phone=f"+919800000{idx + 1:03d}",
            fld_industry=industries[idx % len(industries)],
            fld_city=cities[idx % len(cities)],
            fld_country="India",
            fld_status="active",
            fld_source="direct",
            fld_description="Active client account with ongoing hiring requirements.",
        )
        svc.create(body)
    companies = (
        db.query(Company)
        .filter(Company.fld_is_deleted.is_(False))
        .order_by(Company.fld_created_at.asc())
        .all()
    )
    return companies


def _seed_candidates(db: Session, count: int = 20) -> list[Candidate]:
    svc = CandidateService(db)
    cities = ["Bengaluru", "Hyderabad", "Chennai", "Pune", "Mumbai", "Delhi", "Noida", "Kolkata"]
    base_roles = [
        "Backend Engineer",
        "Frontend Engineer",
        "Full Stack Engineer",
        "QA Engineer",
        "DevOps Engineer",
        "Data Engineer",
        "Business Analyst",
        "Cloud Engineer",
    ]
    first_names = [
        "Aarav", "Ishita", "Rohan", "Priya", "Karthik", "Neha", "Vikram", "Ananya", "Aditya", "Sneha",
        "Rahul", "Pooja", "Sanjay", "Meera", "Nikhil", "Kavya", "Manish", "Divya", "Harish", "Lakshmi",
    ]
    last_names = [
        "Sharma", "Verma", "Mehta", "Nair", "Reddy", "Gupta", "Singh", "Iyer", "Kulkarni", "Patel",
        "Bose", "Mishra", "Das", "Joshi", "Arora", "Menon", "Rao", "Bhat", "Pillai", "Krishnan",
    ]
    for idx in range(1, count + 1):
        role = base_roles[(idx - 1) % len(base_roles)]
        city = cities[(idx - 1) % len(cities)]
        first = first_names[idx - 1]
        last = last_names[idx - 1]
        payload = CandidateCreate(
            fld_first_name=first,
            fld_last_name=last,
            fld_email=f"{first.lower()}.{last.lower()}@example.com",
            fld_phone=f"+917700000{idx:03d}",
            fld_total_experience=float(2 + (idx % 8)),
            fld_current_company=f"{city} Tech Pvt Ltd",
            fld_current_designation=role,
            fld_current_location=city,
            fld_preferred_location=city,
            fld_status="Sourced",
            fld_source="LinkedIn",
            fld_summary=f"{first} {last} is a shortlisted profile for active technology hiring.",
            skills=[
                CandidateSkillIn(
                    fld_skill_name="Python",
                    fld_experience_years=2 + (idx % 5),
                    fld_proficiency="Intermediate",
                ),
                CandidateSkillIn(
                    fld_skill_name="SQL",
                    fld_experience_years=2 + (idx % 5),
                    fld_proficiency="Intermediate",
                ),
            ],
            experience=[
                CandidateExperienceIn(
                    fld_company_name=f"{city} Tech Pvt Ltd",
                    fld_designation=role,
                    fld_start_date=date(2020, 1, 1),
                    fld_end_date=None,
                    fld_responsibilities="Delivered product and support initiatives.",
                )
            ],
            education=[
                CandidateEducationIn(
                    fld_degree="B.Tech",
                    fld_institution=f"{city} Institute of Technology",
                    fld_year_of_passing=2019,
                )
            ],
        )
        svc.create(payload)
    candidates = (
        db.query(Candidate)
        .filter(Candidate.fld_is_deleted.is_(False))
        .order_by(Candidate.fld_created_at.asc())
        .all()
    )
    if len(candidates) != 20:
        raise RuntimeError(f"Expected 20 candidates, found {len(candidates)}")
    return candidates


def _seed_jobs(db: Session, companies: list[Company], users: list[UserAccount], count: int = 12) -> list[Job]:
    svc = JobService(db)
    now = _now().date()
    role_by_id = {str(r.fld_role_id): r.fld_role_name for r in db.query(RoleAccess).all()}
    recruiters = [u for u in users if role_by_id.get(str(u.fld_role_id)) == "Recruiter"]
    managers = [u for u in users if role_by_id.get(str(u.fld_role_id)) == "Manager"]
    titles = [
        "Senior Backend Engineer",
        "Frontend Engineer",
        "Full Stack Developer",
        "QA Automation Engineer",
        "DevOps Engineer",
        "Data Engineer",
        "Business Analyst",
        "Cloud Platform Engineer",
        "Technical Support Lead",
        "Application Security Analyst",
        "Product Analyst",
        "Engineering Manager",
    ]
    for idx in range(1, count + 1):
        company = companies[(idx - 1) % len(companies)]
        recruiter = recruiters[(idx - 1) % len(recruiters)] if recruiters else None
        manager = managers[(idx - 1) % len(managers)] if managers else None
        payload = JobCreate(
            fld_company_id=company.fld_id,
            fld_job_title=titles[idx - 1],
            fld_job_description="Open role with active sourcing and interview pipeline.",
            fld_required_skills="Python, SQL, Communication",
            fld_preferred_skills="Cloud, CI/CD",
            fld_experience_min=2,
            fld_experience_max=8,
            fld_ctc_min=600000,
            fld_ctc_max=1800000,
            fld_location=company.fld_city or "Bengaluru",
            fld_work_mode="hybrid",
            fld_employment_type="full-time",
            fld_no_of_positions=2 + (idx % 3),
            fld_open_positions=1 + (idx % 2),
            fld_priority=["low", "medium", "high", "critical"][(idx - 1) % 4],
            fld_status="open",
            fld_open_date=now,
            fld_close_date=now.replace(year=now.year + 1),
            fld_account_manager_id=manager.fld_id if manager else None,
            fld_assigned_recruiter_id=recruiter.fld_id if recruiter else None,
            fld_notes="Created during baseline data initialization.",
        )
        svc.create(payload)
    jobs = (
        db.query(Job)
        .filter(Job.fld_is_deleted.is_(False))
        .order_by(Job.fld_created_at.asc())
        .all()
    )
    if len(jobs) != 12:
        raise RuntimeError(f"Expected 12 jobs, found {len(jobs)}")
    return jobs


def _seed_requisitions(db: Session, companies: list[Company], users: list[UserAccount], count: int = 10) -> list[Requisition]:
    svc = RequisitionService(db)
    role_by_id = {str(r.fld_role_id): r.fld_role_name for r in db.query(RoleAccess).all()}
    managers = [u for u in users if role_by_id.get(str(u.fld_role_id)) in {"Manager", "Admin"}]
    for idx in range(1, count + 1):
        company = companies[(idx - 1) % len(companies)]
        raised_by = managers[(idx - 1) % len(managers)] if managers else None
        req_code = svc._next_req_code()
        job_title = f"Clean Requisition {idx}"
        priority = ["Low", "Medium", "High"][idx % 3]
        db.execute(
            text(
                """
                INSERT INTO tbl_requisitions (
                  fld_id, fld_code, fld_role, fld_dept, fld_company, fld_recruiter, fld_status, fld_priority,
                  fld_days_open, fld_created_at, fld_is_deleted, fld_updated_at,
                  fld_req_code, fld_job_title, fld_company_id, fld_industry, fld_location,
                  fld_employment_type, fld_work_mode, fld_no_of_openings, fld_raised_by, fld_approved_by, fld_approval_notes
                ) VALUES (
                  gen_random_uuid(), :fld_code, :fld_role, :fld_dept, :fld_company, :fld_recruiter, :fld_status, :fld_priority,
                  :fld_days_open, NOW(), FALSE, NOW(),
                  :fld_req_code, :fld_job_title, :fld_company_id, :fld_industry, :fld_location,
                  :fld_employment_type, :fld_work_mode, :fld_no_of_openings, :fld_raised_by, NULL, NULL
                )
                """
            ),
            {
                "fld_code": req_code,
                "fld_role": job_title,
                "fld_dept": company.fld_industry or "IT Services",
                "fld_company": company.fld_company_name or company.fld_display_name or "Company",
                "fld_recruiter": "Assigned Recruiter",
                "fld_status": "Draft",
                "fld_priority": priority,
                "fld_days_open": 0,
                "fld_req_code": req_code,
                "fld_job_title": job_title,
                "fld_company_id": company.fld_id,
                "fld_industry": company.fld_industry,
                "fld_location": company.fld_city,
                "fld_employment_type": "Full-time",
                "fld_work_mode": "Hybrid",
                "fld_no_of_openings": 1 + (idx % 3),
                "fld_raised_by": raised_by.fld_id if raised_by else None,
            },
        )
    db.commit()
    reqs = (
        db.query(Requisition)
        .filter(Requisition.fld_is_deleted.is_(False))
        .order_by(Requisition.fld_created_at.asc())
        .all()
    )
    if len(reqs) != 10:
        raise RuntimeError(f"Expected 10 requisitions, found {len(reqs)}")
    return reqs


def _verify(db: Session) -> None:
    users = db.query(UserAccount).filter(UserAccount.fld_is_deleted.is_(False)).count()
    candidates = db.query(Candidate).filter(Candidate.fld_is_deleted.is_(False)).count()
    jobs = db.query(Job).filter(Job.fld_is_deleted.is_(False)).count()
    reqs = db.query(Requisition).filter(Requisition.fld_is_deleted.is_(False)).count()
    companies = db.query(Company).filter(Company.fld_is_deleted.is_(False)).count()

    print("Counts after reset:")
    print(f"  users={users}, companies={companies}, candidates={candidates}, jobs={jobs}, requisitions={reqs}")

    if users != 15 or candidates != 20 or jobs != 12 or reqs != 10:
        raise RuntimeError("Final counts do not match requested target")

    company_codes = [x[0] for x in db.query(Company.fld_company_code).filter(Company.fld_is_deleted.is_(False)).all()]
    job_codes = [x[0] for x in db.query(Job.fld_job_code).filter(Job.fld_is_deleted.is_(False)).all()]
    candidate_codes = [x[0] for x in db.query(Candidate.fld_candidate_code).filter(Candidate.fld_is_deleted.is_(False)).all()]
    req_codes = [x[0] for x in db.query(Requisition.fld_req_code).filter(Requisition.fld_is_deleted.is_(False)).all()]

    if len(set(company_codes)) != len(company_codes):
        raise RuntimeError("Duplicate company codes found")
    if len(set(job_codes)) != len(job_codes):
        raise RuntimeError("Duplicate job codes found")
    if len(set(candidate_codes)) != len(candidate_codes):
        raise RuntimeError("Duplicate candidate codes found")
    if len(set(req_codes)) != len(req_codes):
        raise RuntimeError("Duplicate requisition codes found")

    print("ID uniqueness check passed.")
    print(f"  sample company code: {company_codes[0] if company_codes else 'N/A'}")
    print(f"  sample job code: {job_codes[0] if job_codes else 'N/A'}")
    print(f"  sample candidate code: {candidate_codes[0] if candidate_codes else 'N/A'}")
    print(f"  sample requisition code: {req_codes[0] if req_codes else 'N/A'}")


def main() -> int:
    db = SessionLocal()
    try:
        print("Starting full clean data reset...")
        _wipe_all(db)
        users = _seed_users(db)
        companies = _seed_companies(db, count=8)
        _seed_candidates(db, count=20)
        _seed_jobs(db, companies=companies, users=users, count=12)
        _seed_requisitions(db, companies=companies, users=users, count=10)
        _verify(db)
        print("Full clean reset completed successfully.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
