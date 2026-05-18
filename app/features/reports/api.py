from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import date, datetime, time, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.audit.models import AuditLog
from app.features.candidates.models import Candidate
from app.features.companies.models import Company
from app.features.hr.models import OnboardingRecord
from app.features.interviews.models import Interview
from app.features.jobs.models import CandidateSubmission, Job
from app.features.reports.schemas import ReportColumn, ReportResponse
from app.features.users.models import UserAccount
from app.shared.db import get_db


router = APIRouter()

REPORT_TITLES = {
    "open-position": "Open Position",
    "recruitment-pipeline": "Recruitment Pipeline",
    "candidate-status": "Candidate Status",
    "interview-schedule": "Interview Schedule",
    "offer-joining": "Offer & Joining",
    "recruiter-performance": "Recruiter Performance",
    "time-to-hire": "Time-to-Hire",
    "candidate-source": "Candidate Source",
    "client-hiring": "Client Hiring",
    "onboarding-status": "Onboarding Status",
    "monthly-hiring-summary": "Monthly Hiring Summary",
    "activity-audit-log": "Activity & Audit Log",
}


def _dt_range(date_from: date | None, date_to: date | None) -> tuple[datetime | None, datetime | None]:
    start = datetime.combine(date_from, time.min, tzinfo=timezone.utc) if date_from else None
    end = datetime.combine(date_to, time.max, tzinfo=timezone.utc) if date_to else None
    return start, end


def _fmt(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, uuid.UUID):
        return str(value)
    return value


def _columns(*items: tuple[str, str]) -> list[ReportColumn]:
    return [ReportColumn(key=key, label=label) for key, label in items]


def _date_filter(query, column, start: datetime | None, end: datetime | None):
    if start is not None:
        query = query.filter(column >= start)
    if end is not None:
        query = query.filter(column <= end)
    return query


@router.get("/{report_type}", response_model=ReportResponse)
def get_report(
    report_type: str,
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    recruiter: str | None = Query(default=None),
    client: str | None = Query(default=None),
    job: str | None = Query(default=None),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    if report_type not in REPORT_TITLES:
        raise HTTPException(status_code=404, detail="Report type not found")
    start, end = _dt_range(date_from, date_to)
    recruiter_id = None
    job_id = None
    client_id = None
    for raw, target in ((recruiter, "recruiter"), (job, "job"), (client, "client")):
        if raw:
            try:
                parsed = uuid.UUID(raw)
            except ValueError:
                parsed = None
            if target == "recruiter":
                recruiter_id = parsed
            elif target == "job":
                job_id = parsed
            else:
                client_id = parsed

    rows: list[dict[str, Any]]
    columns: list[ReportColumn]

    if report_type == "open-position":
        q = db.query(Job, Company.fld_company_name).outerjoin(Company, Job.fld_company_id == Company.fld_id).filter(
            Job.fld_is_deleted.is_(False),
            func.lower(func.coalesce(Job.fld_status, "")).in_(["open", "active"]),
        )
        if recruiter_id:
            q = q.filter(Job.fld_assigned_recruiter_id == recruiter_id)
        if client_id:
            q = q.filter(Job.fld_company_id == client_id)
        if status:
            q = q.filter(func.lower(func.coalesce(Job.fld_status, "")) == status.lower())
        rows = [
            {
                "job_code": j.fld_job_code,
                "job_title": j.fld_job_title,
                "client": company or "",
                "open_positions": j.fld_open_positions or j.fld_no_of_positions or 0,
                "status": j.fld_status,
                "priority": j.fld_priority,
                "open_date": _fmt(j.fld_open_date),
            }
            for j, company in q.order_by(Job.fld_created_at.desc()).all()
        ]
        columns = _columns(("job_code", "Job ID"), ("job_title", "Position"), ("client", "Client"), ("open_positions", "Open"), ("status", "Status"), ("priority", "Priority"), ("open_date", "Open Date"))

    elif report_type in {"recruitment-pipeline", "candidate-status", "offer-joining"}:
        q = db.query(CandidateSubmission, Candidate, Job).outerjoin(
            Candidate, CandidateSubmission.fld_candidate_id == Candidate.fld_id
        ).outerjoin(Job, CandidateSubmission.fld_job_id == Job.fld_id).filter(CandidateSubmission.fld_is_deleted.is_(False))
        q = _date_filter(q, CandidateSubmission.fld_submission_date, start, end)
        if recruiter_id:
            q = q.filter(CandidateSubmission.fld_submitted_by == recruiter_id)
        if job_id:
            q = q.filter(CandidateSubmission.fld_job_id == job_id)
        if status:
            q = q.filter(func.lower(func.coalesce(CandidateSubmission.fld_status, "")) == status.lower())
        if report_type == "offer-joining":
            q = q.filter(func.lower(func.coalesce(CandidateSubmission.fld_status, "")).in_(["offered", "offer", "offer released", "hired", "onboarded"]))
        rows = [
            {
                "candidate": f"{c.fld_first_name or ''} {c.fld_last_name or ''}".strip() if c else "",
                "job": j.fld_job_title if j else "",
                "status": s.fld_status or "",
                "submitted_on": _fmt(s.fld_submission_date or s.fld_created_at),
                "updated_on": _fmt(s.fld_updated_at),
            }
            for s, c, j in q.order_by(CandidateSubmission.fld_created_at.desc()).all()
        ]
        columns = _columns(("candidate", "Candidate"), ("job", "Job"), ("status", "Status"), ("submitted_on", "Submitted"), ("updated_on", "Updated"))

    elif report_type == "interview-schedule":
        q = db.query(Interview, Candidate, Job).outerjoin(Candidate, Interview.fld_candidate_id == Candidate.fld_id).outerjoin(Job, Interview.fld_job_id == Job.fld_id)
        q = _date_filter(q, Interview.fld_scheduled_at, start, end)
        if recruiter_id:
            q = q.filter(Interview.fld_created_by == recruiter_id)
        if job_id:
            q = q.filter(Interview.fld_job_id == job_id)
        if status:
            q = q.filter(func.lower(func.coalesce(Interview.fld_status, "")) == status.lower())
        rows = [
            {
                "candidate": f"{c.fld_first_name or ''} {c.fld_last_name or ''}".strip() if c else "",
                "job": j.fld_job_title if j else "",
                "scheduled_at": _fmt(i.fld_scheduled_at),
                "interviewer": i.fld_interviewer_name or "",
                "mode": i.fld_mode or "",
                "status": i.fld_status or "",
            }
            for i, c, j in q.order_by(Interview.fld_scheduled_at.desc().nullslast()).all()
        ]
        columns = _columns(("candidate", "Candidate"), ("job", "Job"), ("scheduled_at", "Scheduled"), ("interviewer", "Interviewer"), ("mode", "Mode"), ("status", "Status"))

    elif report_type == "recruiter-performance":
        recruiters = db.query(UserAccount).filter(UserAccount.fld_is_deleted.is_(False)).all()
        rows = []
        for user in recruiters:
            submissions_q = db.query(CandidateSubmission).filter(CandidateSubmission.fld_submitted_by == user.fld_id, CandidateSubmission.fld_is_deleted.is_(False))
            submissions_q = _date_filter(submissions_q, CandidateSubmission.fld_submission_date, start, end)
            submissions = submissions_q.all()
            if recruiter_id and user.fld_id != recruiter_id:
                continue
            if not submissions and recruiter_id is None:
                continue
            rows.append(
                {
                    "recruiter": f"{user.fld_firstname} {user.fld_lastname}".strip(),
                    "applications": len(submissions),
                    "interviews": db.query(Interview).filter(Interview.fld_created_by == user.fld_id).count(),
                    "offers": sum(1 for s in submissions if (s.fld_status or "").lower() in {"offered", "offer", "offer released"}),
                    "hires": sum(1 for s in submissions if (s.fld_status or "").lower() in {"hired", "onboarded"}),
                }
            )
        columns = _columns(("recruiter", "Recruiter"), ("applications", "Applications"), ("interviews", "Interviews"), ("offers", "Offers"), ("hires", "Hires"))

    elif report_type == "time-to-hire":
        q = db.query(CandidateSubmission, Job).outerjoin(Job, CandidateSubmission.fld_job_id == Job.fld_id).filter(
            CandidateSubmission.fld_is_deleted.is_(False),
            func.lower(func.coalesce(CandidateSubmission.fld_status, "")).in_(["hired", "onboarded"]),
        )
        q = _date_filter(q, CandidateSubmission.fld_submission_date, start, end)
        rows = []
        for s, j in q.order_by(CandidateSubmission.fld_updated_at.desc()).all():
            submitted = s.fld_submission_date or s.fld_created_at
            completed = s.fld_updated_at or s.fld_created_at
            days = max(0, (completed - submitted).days) if submitted and completed else 0
            rows.append({"job": j.fld_job_title if j else "", "status": s.fld_status, "submitted_on": _fmt(submitted), "completed_on": _fmt(completed), "days": days})
        columns = _columns(("job", "Job"), ("status", "Status"), ("submitted_on", "Submitted"), ("completed_on", "Completed"), ("days", "Days"))

    elif report_type == "candidate-source":
        q = db.query(Candidate.fld_source, func.count(Candidate.fld_id)).filter(Candidate.fld_is_deleted.is_(False)).group_by(Candidate.fld_source)
        rows = [{"source": source or "Unknown", "candidates": count} for source, count in q.all()]
        columns = _columns(("source", "Source"), ("candidates", "Candidates"))

    elif report_type == "client-hiring":
        q = db.query(Company, func.count(Job.fld_id)).outerjoin(Job, Company.fld_id == Job.fld_company_id).filter(Company.fld_is_deleted.is_(False)).group_by(Company.fld_id)
        rows = [{"client": c.fld_company_name or c.fld_display_name or "", "jobs": count, "status": c.fld_status or ""} for c, count in q.all()]
        columns = _columns(("client", "Client"), ("jobs", "Jobs"), ("status", "Status"))

    elif report_type == "onboarding-status":
        q = db.query(OnboardingRecord).filter(OnboardingRecord.is_deleted.is_(False))
        if status:
            q = q.filter(func.lower(func.coalesce(OnboardingRecord.status, "")) == status.lower())
        rows = [
            {"candidate": r.candidate_name, "role": r.role, "company": r.company, "joining_date": _fmt(r.joining_date), "progress": r.progress_percent, "status": r.status}
            for r in q.order_by(OnboardingRecord.created_at.desc()).all()
        ]
        columns = _columns(("candidate", "Candidate"), ("role", "Role"), ("company", "Company"), ("joining_date", "Joining"), ("progress", "Progress"), ("status", "Status"))

    elif report_type == "monthly-hiring-summary":
        q = db.query(CandidateSubmission).filter(CandidateSubmission.fld_is_deleted.is_(False))
        q = _date_filter(q, CandidateSubmission.fld_submission_date, start, end)
        buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"applications": 0, "offers": 0, "hires": 0})
        for row in q.all():
            dt = row.fld_submission_date or row.fld_created_at
            month = dt.strftime("%Y-%m") if dt else "Unknown"
            status_key = (row.fld_status or "").lower()
            buckets[month]["applications"] += 1
            if status_key in {"offered", "offer", "offer released"}:
                buckets[month]["offers"] += 1
            if status_key in {"hired", "onboarded"}:
                buckets[month]["hires"] += 1
        rows = [{"month": month, **values} for month, values in sorted(buckets.items())]
        columns = _columns(("month", "Month"), ("applications", "Applications"), ("offers", "Offers"), ("hires", "Hires"))

    else:
        q = db.query(AuditLog).filter(AuditLog.is_deleted.is_(False))
        q = _date_filter(q, AuditLog.created_at, start, end)
        rows = [
            {"date": _fmt(a.created_at), "actor": a.actor_email, "action": a.action, "entity": a.entity, "entity_id": a.entity_id}
            for a in q.order_by(AuditLog.created_at.desc()).limit(500).all()
        ]
        columns = _columns(("date", "Date"), ("actor", "Actor"), ("action", "Action"), ("entity", "Entity"), ("entity_id", "Entity ID"))

    return ReportResponse(
        report_type=report_type,
        title=REPORT_TITLES[report_type],
        columns=columns,
        rows=rows,
        summary={"total_rows": len(rows)},
    )
