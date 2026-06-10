from __future__ import annotations

import uuid
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.features.interviews.models import Interview
from app.features.jobs.models import CandidateSubmission, Job
from app.features.tasks.models import Task


class RecruiterService:
    def __init__(self, db: Session):
        self.db = db

    def _job_ids_for_recruiter(self, recruiter_id: uuid.UUID) -> list[uuid.UUID]:
        rows = (
            self.db.query(Job.fld_id)
            .filter(
                Job.fld_is_deleted.is_(False),
                Job.fld_assigned_recruiter_id == recruiter_id,
            )
            .all()
        )
        return [r[0] for r in rows]

    @staticmethod
    def _day_bounds(day: date) -> tuple[datetime, datetime]:
        return (
            datetime.combine(day, time.min, tzinfo=timezone.utc),
            datetime.combine(day, time.max, tzinfo=timezone.utc),
        )

    @staticmethod
    def _hire_days(row: CandidateSubmission) -> float | None:
        hired_statuses = {"hired", "onboarded"}
        if (row.fld_status or "").strip().lower() not in hired_statuses:
            return None
        submitted = row.fld_submission_date or row.fld_created_at
        completed = row.fld_updated_at or row.fld_created_at
        if not submitted or not completed:
            return None
        if submitted.tzinfo is None:
            submitted = submitted.replace(tzinfo=timezone.utc)
        if completed.tzinfo is None:
            completed = completed.replace(tzinfo=timezone.utc)
        return max(0.0, (completed - submitted).total_seconds() / 86400)

    def dashboard_summary(self, recruiter_id: uuid.UUID) -> dict:
        today = datetime.now(timezone.utc).date()
        yesterday = today - timedelta(days=1)
        last_7_start = today - timedelta(days=6)
        prev_7_start = today - timedelta(days=13)
        prev_7_end = today - timedelta(days=7)

        job_ids = self._job_ids_for_recruiter(recruiter_id)

        active_jobs_q = self.db.query(Job).filter(
            Job.fld_is_deleted.is_(False),
            Job.fld_assigned_recruiter_id == recruiter_id,
            func.lower(func.coalesce(Job.fld_status, "")).in_(["open", "active"]),
        )
        active_jobs = active_jobs_q.count()

        last_7_jobs = (
            self.db.query(Job)
            .filter(
                Job.fld_is_deleted.is_(False),
                Job.fld_assigned_recruiter_id == recruiter_id,
                Job.fld_created_at >= datetime.combine(last_7_start, time.min, tzinfo=timezone.utc),
            )
            .count()
        )
        prev_7_jobs = (
            self.db.query(Job)
            .filter(
                Job.fld_is_deleted.is_(False),
                Job.fld_assigned_recruiter_id == recruiter_id,
                Job.fld_created_at >= datetime.combine(prev_7_start, time.min, tzinfo=timezone.utc),
                Job.fld_created_at < datetime.combine(prev_7_end, time.min, tzinfo=timezone.utc),
            )
            .count()
        )
        active_jobs_delta = last_7_jobs - prev_7_jobs

        pipeline_candidates = 0
        last_7_submissions = 0
        prev_7_submissions = 0
        if job_ids:
            pipeline_candidates = (
                self.db.query(CandidateSubmission)
                .filter(
                    CandidateSubmission.fld_is_deleted.is_(False),
                    CandidateSubmission.fld_job_id.in_(job_ids),
                )
                .count()
            )
            last_7_submissions = (
                self.db.query(CandidateSubmission)
                .filter(
                    CandidateSubmission.fld_is_deleted.is_(False),
                    CandidateSubmission.fld_job_id.in_(job_ids),
                    CandidateSubmission.fld_created_at >= datetime.combine(last_7_start, time.min, tzinfo=timezone.utc),
                )
                .count()
            )
            prev_7_submissions = (
                self.db.query(CandidateSubmission)
                .filter(
                    CandidateSubmission.fld_is_deleted.is_(False),
                    CandidateSubmission.fld_job_id.in_(job_ids),
                    CandidateSubmission.fld_created_at >= datetime.combine(prev_7_start, time.min, tzinfo=timezone.utc),
                    CandidateSubmission.fld_created_at < datetime.combine(prev_7_end, time.min, tzinfo=timezone.utc),
                )
                .count()
            )
        pipeline_candidates_delta = last_7_submissions - prev_7_submissions

        today_start, today_end = self._day_bounds(today)
        yesterday_start, yesterday_end = self._day_bounds(yesterday)

        interviews_today_q = self.db.query(Interview).filter(
            Interview.fld_scheduled_at >= today_start,
            Interview.fld_scheduled_at <= today_end,
        )
        interviews_yesterday_q = self.db.query(Interview).filter(
            Interview.fld_scheduled_at >= yesterday_start,
            Interview.fld_scheduled_at <= yesterday_end,
        )
        if job_ids:
            interviews_today_q = interviews_today_q.filter(Interview.fld_job_id.in_(job_ids))
            interviews_yesterday_q = interviews_yesterday_q.filter(Interview.fld_job_id.in_(job_ids))
        else:
            interviews_today_q = interviews_today_q.filter(Interview.fld_job_id.in_([]))
            interviews_yesterday_q = interviews_yesterday_q.filter(Interview.fld_job_id.in_([]))

        interviews_today = interviews_today_q.count()
        interviews_yesterday = interviews_yesterday_q.count()
        interviews_today_delta = interviews_today - interviews_yesterday

        hire_days_all: list[float] = []
        hire_days_recent: list[float] = []
        hire_days_previous: list[float] = []
        recent_cutoff = datetime.combine(today - timedelta(days=30), time.min, tzinfo=timezone.utc)
        prev_cutoff = datetime.combine(today - timedelta(days=60), time.min, tzinfo=timezone.utc)

        if job_ids:
            hired_rows = (
                self.db.query(CandidateSubmission)
                .filter(
                    CandidateSubmission.fld_is_deleted.is_(False),
                    CandidateSubmission.fld_job_id.in_(job_ids),
                )
                .all()
            )
            for row in hired_rows:
                days = self._hire_days(row)
                if days is None:
                    continue
                hire_days_all.append(days)
                completed = row.fld_updated_at or row.fld_created_at
                if completed:
                    if completed.tzinfo is None:
                        completed = completed.replace(tzinfo=timezone.utc)
                    if completed >= recent_cutoff:
                        hire_days_recent.append(days)
                    elif completed >= prev_cutoff:
                        hire_days_previous.append(days)

        avg_time_to_hire_days = round(sum(hire_days_all) / len(hire_days_all)) if hire_days_all else None
        avg_recent = round(sum(hire_days_recent) / len(hire_days_recent)) if hire_days_recent else None
        avg_previous = round(sum(hire_days_previous) / len(hire_days_previous)) if hire_days_previous else None
        avg_time_to_hire_delta = (
            avg_recent - avg_previous
            if avg_recent is not None and avg_previous is not None
            else None
        )

        pending_tasks = (
            self.db.query(Task)
            .filter(
                Task.fld_assigned_to == recruiter_id,
                func.lower(func.coalesce(Task.fld_status, "")) == "pending",
            )
            .count()
        )

        return {
            "active_jobs": active_jobs,
            "active_jobs_delta": active_jobs_delta,
            "pipeline_candidates": pipeline_candidates,
            "pipeline_candidates_delta": pipeline_candidates_delta,
            "interviews_today": interviews_today,
            "interviews_today_delta": interviews_today_delta,
            "avg_time_to_hire_days": avg_time_to_hire_days,
            "avg_time_to_hire_delta": avg_time_to_hire_delta,
            "pending_tasks": pending_tasks,
        }
