from __future__ import annotations

from datetime import date, datetime, time, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.interviews.schemas import (
    InterviewCreate,
    InterviewList,
    InterviewOut,
    InterviewUpdate,
)
from app.features.interviews.service import InterviewService
from app.shared.db import get_db

router = APIRouter()


def _enrich(interview, db: Session) -> dict:
    from app.features.jobs.models import Job
    from app.features.candidates.models import Candidate

    out = {
        "fld_id": interview.fld_id,
        "fld_job_id": interview.fld_job_id,
        "fld_candidate_id": interview.fld_candidate_id,
        "fld_interviewer_name": interview.fld_interviewer_name,
        "fld_scheduled_at": interview.fld_scheduled_at,
        "fld_duration_minutes": interview.fld_duration_minutes,
        "fld_interview_type": interview.fld_interview_type,
        "fld_mode": interview.fld_mode,
        "fld_status": interview.fld_status,
        "fld_result": interview.fld_result,
        "fld_notes": interview.fld_notes,
        "fld_feedback": interview.fld_feedback,
        "fld_rating": None,
        "fld_created_by": interview.fld_created_by,
        "fld_created_at": interview.fld_created_at,
        "fld_updated_at": interview.fld_updated_at,
        "job_title": None,
        "candidate_name": None,
    }
    if interview.fld_job_id:
        job = db.query(Job).filter(Job.fld_id == interview.fld_job_id).first()
        if job:
            out["job_title"] = job.fld_job_title
    if interview.fld_candidate_id:
        cand = db.query(Candidate).filter(Candidate.fld_id == interview.fld_candidate_id).first()
        if cand:
            out["candidate_name"] = f"{cand.fld_first_name or ''} {cand.fld_last_name or ''}".strip()
    level_result, level_rating = InterviewService(db)._rating_and_result_for_interview(interview)
    out["fld_result"] = level_result
    out["fld_rating"] = level_rating
    return out


@router.get("", response_model=InterviewList)
def list_interviews(
    job_id: str | None = Query(default=None),
    candidate_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    created_by: str | None = Query(default=None),
    scheduled_day: date | None = Query(default=None),
    scheduled_from: datetime | None = Query(default=None),
    scheduled_to: datetime | None = Query(default=None),
    sort_by: str = Query(default="fld_created_at"),
    sort_order: str = Query(default="desc"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    role_name = _user.role.fld_role_name if _user.role else ""
    if role_name == "Recruiter":
        created_by = str(_user.fld_id)

    # If a calendar day is provided, compute server-day bounds.
    # This avoids client/server timezone drift. Current codebase uses UTC consistently.
    if scheduled_day is not None:
        scheduled_from = datetime.combine(scheduled_day, time.min, tzinfo=timezone.utc)
        scheduled_to = datetime.combine(scheduled_day, time.max, tzinfo=timezone.utc)

    svc = InterviewService(db)
    # list() now returns pre-enriched dicts — no N+1 queries
    items, total = svc.list(
        job_id=job_id,
        candidate_id=candidate_id,
        status=status,
        created_by=created_by,
        scheduled_from=scheduled_from,
        scheduled_to=scheduled_to,
        sort_by=sort_by,
        sort_order=sort_order,
        limit=limit,
        offset=offset,
    )
    return InterviewList(data=items, total=total)


@router.post("", response_model=InterviewOut, status_code=status.HTTP_201_CREATED)
def create_interview(
    body: InterviewCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = InterviewService(db)
    interview = svc.create(body)
    return _enrich(interview, db)


@router.patch("/{interview_id}", response_model=InterviewOut)
def update_interview(
    interview_id: str,
    body: InterviewUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = InterviewService(db)
    interview = svc.update(interview_id, body)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    return _enrich(interview, db)


@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_interview(
    interview_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = InterviewService(db)
    if not svc.delete(interview_id):
        raise HTTPException(status_code=404, detail="Interview not found")
