from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.analytics.schemas import (
    AdminRecruitmentDashboardResponse,
    ManagerDashboardResponse,
    ManagerKpi,
    PipelineMetric,
    RequisitionRow,
    TeamStatusRow,
)
from app.features.analytics.service import AnalyticsService
from app.features.companies.models import Company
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

    kpis = [
        ManagerKpi(label="Open Requisitions", value="2", delta="+12% vs last mo", delta_dir="up"),
        ManagerKpi(label="Team Placements", value="57", delta="+14% this month", delta_dir="up"),
        ManagerKpi(label="Total Sourced", value="635", delta="+8% by my team", delta_dir="up"),
        ManagerKpi(label="Avg. Time to Fill", value="18d", delta="-10% vs last mo", delta_dir="down"),
    ]
    pipeline = [
        PipelineMetric(label="Sourced", value=847, delta="+57"),
        PipelineMetric(label="Screened", value=512, delta="+32"),
        PipelineMetric(label="Interview", value=234, delta="+24"),
        PipelineMetric(label="Offered", value=89, delta="-8"),
        PipelineMetric(label="Hired", value=41, delta="+5"),
    ]
    team = [
        TeamStatusRow(name="Ava Thompson", status="In Office", active_jobs=7),
        TeamStatusRow(name="Marcus Lee", status="Online", active_jobs=5),
        TeamStatusRow(name="Priya Sharma", status="Away", active_jobs=4),
        TeamStatusRow(name="James O'Brien", status="Offline", active_jobs=2),
        TeamStatusRow(name="Sofia Mendez", status="Online", active_jobs=6),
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
