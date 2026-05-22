from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.analytics.schemas import (
    AdminRecruitmentDashboardResponse,
    HrTeamAnalyticsResponse,
    ManagerDashboardResponse,
    ManagerKpi,
    PipelineMetric,
    RequisitionRow,
    TeamStatusRow,
)
from app.features.analytics.service import AnalyticsService
from app.features.companies.models import Company
from app.features.jobs.models import CandidateSubmission, Job
from app.features.requisitions.models import Requisition
from app.features.users.models import UserAccount
from app.shared.db import get_db


router = APIRouter()


@router.get("/admin/recruitment-dashboard", response_model=AdminRecruitmentDashboardResponse)
def admin_recruitment_dashboard(
    preset: str = Query(default="last_30_days", pattern="^(today|last_7_days|last_30_days|quarter|year|custom)$"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    recruiter_ids: list[str] = Query(default=[]),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    parsed_recruiter_ids: list[uuid.UUID] = []
    for value in recruiter_ids:
        try:
            parsed_recruiter_ids.append(uuid.UUID(str(value)))
        except Exception:
            continue
    return AnalyticsService(db).admin_recruitment_dashboard(
        preset=preset,
        date_from=date_from,
        date_to=date_to,
        recruiter_ids=parsed_recruiter_ids,
    )


@router.get("/manager-dashboard", response_model=ManagerDashboardResponse)
def manager_dashboard(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager")),
):
    svc = AnalyticsService(db)
    svc.seed_if_empty()

    open_requisitions = db.query(Requisition).filter(
        Requisition.fld_is_deleted.is_(False),
        Requisition.fld_status.notin_(["Closed", "Cancelled", "Rejected"]),
    ).count()
    open_jobs = db.query(Job).filter(
        Job.fld_is_deleted.is_(False),
        Job.fld_status.in_(["Open", "Active"]),
    ).count()
    submissions = db.query(CandidateSubmission).filter(CandidateSubmission.fld_is_deleted.is_(False)).all()
    placements = sum(1 for row in submissions if (row.fld_status or "").strip().lower() in {"hired", "onboarded"})
    sourced = len(submissions)
    kpis = [
        ManagerKpi(label="Open Requisitions", value=str(open_requisitions), delta="", delta_dir="up"),
        ManagerKpi(label="Open Jobs", value=str(open_jobs), delta="", delta_dir="up"),
        ManagerKpi(label="Total Sourced", value=str(sourced), delta="", delta_dir="up"),
        ManagerKpi(label="Team Placements", value=str(placements), delta="", delta_dir="up"),
    ]
    status_counts: dict[str, int] = {}
    for row in submissions:
        label = (row.fld_status or "Sourced").strip() or "Sourced"
        status_counts[label] = status_counts.get(label, 0) + 1
    pipeline = [PipelineMetric(label=label, value=value, delta="") for label, value in sorted(status_counts.items())]
    recruiters = db.query(UserAccount).filter(UserAccount.fld_is_deleted.is_(False)).order_by(UserAccount.fld_firstname.asc()).all()
    team = [
        TeamStatusRow(
            name=f"{user.fld_firstname} {user.fld_lastname}".strip(),
            status="Active" if user.fld_is_active else "Inactive",
            active_jobs=db.query(Job).filter(Job.fld_assigned_recruiter_id == user.fld_id, Job.fld_is_deleted.is_(False)).count(),
        )
        for user in recruiters
    ]

    now = datetime.now(timezone.utc)
    rows = (
        db.query(Requisition, Company.fld_company_name, UserAccount.fld_firstname, UserAccount.fld_lastname)
        .outerjoin(Company, Requisition.fld_company_id == Company.fld_id)
        .outerjoin(UserAccount, Requisition.fld_raised_by == UserAccount.fld_id)
        .filter(Requisition.fld_is_deleted.is_(False))
        .order_by(Requisition.fld_created_at.desc())
        .all()
    )
    reqs: list[RequisitionRow] = []
    for r, company_name, fn, ln in rows:
        recruiter = f"{fn or ''} {ln or ''}".strip() or "—"
        created = r.fld_created_at
        if created and created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        days_open = max(0, (now - created).days) if created else 0
        reqs.append(
            RequisitionRow(
                code=r.fld_req_code,
                role=r.fld_job_title,
                dept=r.fld_industry or "",
                company=company_name or "—",
                recruiter=recruiter,
                status=r.fld_status,
                priority=r.fld_priority,
                days_open=days_open,
            )
        )

    return ManagerDashboardResponse(kpis=kpis, pipeline=pipeline, team=team, requisitions=reqs)


@router.get("/hr-manager/team", response_model=HrTeamAnalyticsResponse)
def hr_manager_team_analytics(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Manager")),
):
    return AnalyticsService(db).manager_team_analytics(_user.fld_id)
