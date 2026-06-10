from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.candidates.models import Candidate
from app.features.jobs.models import CandidateSubmission, Job
from app.features.recruiter.schemas import NewApplicationItem, NewApplicationList, RecruiterDashboardSummary
from app.features.recruiter.service import RecruiterService
from app.shared.db import get_db


router = APIRouter()


@router.get("/dashboard-summary", response_model=RecruiterDashboardSummary)
def dashboard_summary(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    role = _user.role.fld_role_name if _user.role else ""
    recruiter_id = _user.fld_id
    if role != "Recruiter":
        recruiter_id = _user.fld_id
    return RecruiterService(db).dashboard_summary(recruiter_id)


@router.get("/new-applications", response_model=NewApplicationList)
def list_new_applications(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    role = _user.role.fld_role_name if _user.role else ""
    q = (
        db.query(CandidateSubmission, Candidate, Job)
        .join(Candidate, Candidate.fld_id == CandidateSubmission.fld_candidate_id)
        .join(Job, Job.fld_id == CandidateSubmission.fld_job_id)
        .filter(
            CandidateSubmission.fld_is_deleted.is_(False),
            Candidate.fld_is_deleted.is_(False),
            Job.fld_is_deleted.is_(False),
        )
    )
    if role == "Recruiter":
        q = q.filter(Job.fld_assigned_recruiter_id == _user.fld_id)

    rows = (
        q.order_by(CandidateSubmission.fld_created_at.desc(), CandidateSubmission.fld_updated_at.desc())
        .limit(limit)
        .all()
    )

    data = []
    for submission, candidate, job in rows:
        candidate_name = f"{candidate.fld_first_name or ''} {candidate.fld_last_name or ''}".strip() or "-"
        data.append(
            NewApplicationItem(
                submission_id=submission.fld_id,
                candidate_id=candidate.fld_id,
                candidate_name=candidate_name,
                job_id=job.fld_id,
                job_title=job.fld_job_title,
                status=submission.fld_status,
                jd_match_score=None,
                assessment_status=None,
                created_at=submission.fld_created_at,
            )
        )
    return NewApplicationList(data=data)
