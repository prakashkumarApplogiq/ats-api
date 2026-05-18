from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.features.candidates.models import Candidate
from app.features.interviews.models import Interview
from app.features.jobs.models import CandidateSubmission, Job
from app.features.users.models import RoleAccess, UserAccount


class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def seed_if_empty(self) -> None:
        # Requisition data is owned by the requisitions module / API; no legacy seed.
        return

    @staticmethod
    def admin_date_range(
        preset: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> tuple[datetime, datetime]:
        today = datetime.now(timezone.utc).date()
        if preset == "today":
            start = today
            end = today
        elif preset == "last_7_days":
            start = today - timedelta(days=6)
            end = today
        elif preset == "quarter":
            quarter_start_month = ((today.month - 1) // 3) * 3 + 1
            start = date(today.year, quarter_start_month, 1)
            end = today
        elif preset == "year":
            start = date(today.year, 1, 1)
            end = today
        elif preset == "custom" and date_from and date_to:
            start = date_from
            end = date_to
        else:
            start = today - timedelta(days=29)
            end = today
        if end < start:
            start, end = end, start
        return (
            datetime.combine(start, time.min, tzinfo=timezone.utc),
            datetime.combine(end, time.max, tzinfo=timezone.utc),
        )

    def admin_recruitment_dashboard(
        self,
        *,
        preset: str,
        date_from: date | None = None,
        date_to: date | None = None,
        recruiter_ids: list[uuid.UUID] | None = None,
    ) -> dict:
        start_dt, end_dt = self.admin_date_range(preset, date_from, date_to)
        recruiter_ids = recruiter_ids or []

        submissions_q = self.db.query(CandidateSubmission).filter(
            CandidateSubmission.fld_is_deleted.is_(False),
            CandidateSubmission.fld_submission_date >= start_dt,
            CandidateSubmission.fld_submission_date <= end_dt,
        )
        if recruiter_ids:
            submissions_q = submissions_q.filter(CandidateSubmission.fld_submitted_by.in_(recruiter_ids))
        submissions = submissions_q.all()
        total_applications = len(submissions)

        active_jobs_q = self.db.query(Job).filter(
            Job.fld_is_deleted.is_(False),
            func.lower(func.coalesce(Job.fld_status, "")).in_(["open", "active"]),
        )
        if recruiter_ids:
            active_jobs_q = active_jobs_q.filter(Job.fld_assigned_recruiter_id.in_(recruiter_ids))
        total_open_jobs = active_jobs_q.count()

        active_candidates_q = self.db.query(Candidate).filter(Candidate.fld_is_deleted.is_(False))
        if recruiter_ids:
            active_candidates_q = active_candidates_q.filter(Candidate.fld_created_by.in_(recruiter_ids))
        active_candidates = active_candidates_q.filter(
            ~func.lower(func.coalesce(Candidate.fld_status, "")).in_(["drop", "dropped", "rejected", "inactive"])
        ).count()

        hired_statuses = {"hired", "onboarded"}
        offer_statuses = {"offered", "offer", "offer released"}
        hired_submissions = [
            s for s in submissions
            if (s.fld_status or "").strip().lower() in hired_statuses
        ]
        hire_days: list[float] = []
        for row in hired_submissions:
            submitted = row.fld_submission_date or row.fld_created_at
            completed = row.fld_updated_at or row.fld_created_at
            if submitted and completed:
                if submitted.tzinfo is None:
                    submitted = submitted.replace(tzinfo=timezone.utc)
                if completed.tzinfo is None:
                    completed = completed.replace(tzinfo=timezone.utc)
                hire_days.append(max(0.0, (completed - submitted).total_seconds() / 86400))
        offers_released = sum(1 for s in submissions if (s.fld_status or "").strip().lower() in offer_statuses)
        successful_hires = len(hired_submissions)

        interviews_q = self.db.query(Interview).filter(
            Interview.fld_scheduled_at >= start_dt,
            Interview.fld_scheduled_at <= end_dt,
        )
        if recruiter_ids:
            interviews_q = interviews_q.filter(Interview.fld_created_by.in_(recruiter_ids))
        interviews_scheduled = interviews_q.count()

        status_counts: dict[str, int] = defaultdict(int)
        for row in submissions:
            status = (row.fld_status or "Sourced").strip() or "Sourced"
            status_counts[status] += 1
        hiring_pipeline_overview = [
            {"label": stage, "count": count}
            for stage, count in sorted(status_counts.items(), key=lambda item: (-item[1], item[0]))
        ]

        position_status = []
        for label in ["Open", "Closed"]:
            q = self.db.query(Job).filter(Job.fld_is_deleted.is_(False))
            if recruiter_ids:
                q = q.filter(Job.fld_assigned_recruiter_id.in_(recruiter_ids))
            if label == "Open":
                q = q.filter(func.lower(func.coalesce(Job.fld_status, "")).in_(["open", "active"]))
            else:
                q = q.filter(func.lower(func.coalesce(Job.fld_status, "")).in_(["closed", "filled", "cancelled"]))
            position_status.append({"label": label, "count": q.count()})

        recruiter_q = (
            self.db.query(UserAccount)
            .join(RoleAccess, UserAccount.fld_role_id == RoleAccess.fld_role_id)
            .filter(
                RoleAccess.fld_role_name == "Recruiter",
                RoleAccess.fld_is_deleted.is_(False),
                UserAccount.fld_is_deleted.is_(False),
            )
            .order_by(UserAccount.fld_firstname.asc(), UserAccount.fld_lastname.asc())
        )
        if recruiter_ids:
            recruiter_q = recruiter_q.filter(UserAccount.fld_id.in_(recruiter_ids))
        recruiters = recruiter_q.all()

        workload = []
        for recruiter in recruiters:
            rec_submissions = [s for s in submissions if s.fld_submitted_by == recruiter.fld_id]
            applications = len(rec_submissions)
            active_jobs = (
                self.db.query(Job)
                .filter(
                    Job.fld_is_deleted.is_(False),
                    Job.fld_assigned_recruiter_id == recruiter.fld_id,
                    func.lower(func.coalesce(Job.fld_status, "")).in_(["open", "active"]),
                )
                .count()
            )
            interviews = (
                self.db.query(Interview)
                .filter(
                    Interview.fld_created_by == recruiter.fld_id,
                    Interview.fld_created_at >= start_dt,
                    Interview.fld_created_at <= end_dt,
                )
                .count()
            )
            offers = sum(1 for s in rec_submissions if (s.fld_status or "").strip().lower() in offer_statuses)
            hires = sum(1 for s in rec_submissions if (s.fld_status or "").strip().lower() in hired_statuses)
            workload.append(
                {
                    "recruiter_id": str(recruiter.fld_id),
                    "recruiter_name": f"{recruiter.fld_firstname} {recruiter.fld_lastname}".strip(),
                    "applications": applications,
                    "active_jobs": active_jobs,
                    "interviews": interviews,
                    "offers": offers,
                    "hires": hires,
                }
            )

        trend_buckets: dict[str, list[float]] = defaultdict(list)
        for row, days in zip(hired_submissions, hire_days):
            submitted = row.fld_submission_date or row.fld_created_at
            period = submitted.date().isoformat() if submitted else "Unknown"
            trend_buckets[period].append(days)
        time_to_hire_trend = [
            {"period": period, "avg_days": round(sum(values) / len(values), 1)}
            for period, values in sorted(trend_buckets.items())
        ]

        return {
            "kpis": {
                "total_open_jobs": total_open_jobs,
                "active_candidates": active_candidates,
                "interviews_scheduled": interviews_scheduled,
                "offers_released": offers_released,
                "successful_hires": successful_hires,
            },
            "hiring_pipeline_overview": hiring_pipeline_overview,
            "recruiter_performance_summary": workload,
            "position_status": position_status,
            "time_to_hire_trend": time_to_hire_trend,
        }
