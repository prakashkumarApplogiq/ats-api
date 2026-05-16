from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import asc, desc, func
from sqlalchemy.orm import Session

from app.features.interviews.models import Interview
from app.features.interviews.schemas import InterviewCreate, InterviewUpdate
from app.features.jobs.service import JobService


class InterviewService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _interview_notification_recipient_ids(self, interview: Interview) -> list[uuid.UUID]:
        from app.features.jobs.models import Job

        out: set[uuid.UUID] = set()
        if interview.fld_job_id:
            job = self.db.query(Job).filter(Job.fld_id == interview.fld_job_id).first()
            if job and job.fld_assigned_recruiter_id:
                out.add(job.fld_assigned_recruiter_id)
        if interview.fld_created_by:
            out.add(interview.fld_created_by)
        return list(out)

    def _emit_interview_notifications(
        self,
        interview: Interview,
        *,
        notif_type: str,
        title: str,
    ) -> None:
        try:
            from app.features.notifications.service import NotificationService

            ns = NotificationService(self.db)
            iid = str(interview.fld_id)
            link = f"/interviews?focus={iid}"
            msg = (interview.fld_interviewer_name or "")[:200] or None
            for uid in self._interview_notification_recipient_ids(interview):
                ns.emit(
                    user_id=uid,
                    notif_type=notif_type,
                    title=title,
                    message=msg,
                    entity="interview",
                    entity_id=iid,
                    link=link,
                )
        except Exception:
            pass

    def list(
        self,
        job_id: str | None = None,
        candidate_id: str | None = None,
        status: str | None = None,
        created_by: str | None = None,
        scheduled_from: datetime | None = None,
        scheduled_to: datetime | None = None,
        sort_order: str = "asc",
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict], int]:
        """Return enriched dicts in a single joined query — no N+1."""
        from app.features.jobs.models import Job
        from app.features.candidates.models import Candidate

        def apply_filters(stmt):
            if job_id:
                stmt = stmt.filter(Interview.fld_job_id == uuid.UUID(job_id))
            if candidate_id:
                stmt = stmt.filter(Interview.fld_candidate_id == uuid.UUID(candidate_id))
            if status:
                stmt = stmt.filter(Interview.fld_status == status)
            if created_by:
                stmt = stmt.filter(Interview.fld_created_by == uuid.UUID(created_by))
            if scheduled_from is not None:
                stmt = stmt.filter(Interview.fld_scheduled_at >= scheduled_from)
            if scheduled_to is not None:
                stmt = stmt.filter(Interview.fld_scheduled_at <= scheduled_to)
            return stmt

        total = apply_filters(self.db.query(func.count(Interview.fld_id))).scalar() or 0

        q = apply_filters(
            self.db.query(Interview, Job, Candidate)
            .outerjoin(Job, Job.fld_id == Interview.fld_job_id)
            .outerjoin(Candidate, Candidate.fld_id == Interview.fld_candidate_id)
        )
        order_expr = (
            desc(Interview.fld_scheduled_at)
            if (sort_order or "asc").strip().lower() == "desc"
            else asc(Interview.fld_scheduled_at)
        )
        rows = q.order_by(order_expr).offset(offset).limit(limit).all()

        result = []
        for interview, job, cand in rows:
            candidate_name = None
            if cand:
                candidate_name = f"{cand.fld_first_name or ''} {cand.fld_last_name or ''}".strip() or None
            result.append({
                "fld_id": interview.fld_id,
                "fld_job_id": interview.fld_job_id,
                "fld_candidate_id": interview.fld_candidate_id,
                "fld_interviewer_name": interview.fld_interviewer_name,
                "fld_scheduled_at": interview.fld_scheduled_at,
                "fld_duration_minutes": interview.fld_duration_minutes,
                "fld_interview_type": interview.fld_interview_type,
                "fld_mode": interview.fld_mode,
                "fld_status": interview.fld_status,
                "fld_notes": interview.fld_notes,
                "fld_feedback": interview.fld_feedback,
                "fld_created_by": interview.fld_created_by,
                "fld_created_at": interview.fld_created_at,
                "fld_updated_at": interview.fld_updated_at,
                "job_title": job.fld_job_title if job else None,
                "candidate_name": candidate_name,
            })
        return result, total

    def get(self, interview_id: str) -> Interview | None:
        return self.db.query(Interview).filter(Interview.fld_id == uuid.UUID(interview_id)).first()

    def create(self, data: InterviewCreate) -> Interview:
        interview = Interview(
            fld_job_id=data.fld_job_id,
            fld_candidate_id=data.fld_candidate_id,
            fld_interviewer_name=data.fld_interviewer_name,
            fld_scheduled_at=data.fld_scheduled_at,
            fld_duration_minutes=data.fld_duration_minutes or 60,
            fld_interview_type=data.fld_interview_type,
            fld_mode=data.fld_mode,
            fld_status=data.fld_status or "Scheduled",
            fld_result=data.fld_result,
            fld_notes=data.fld_notes,
            fld_feedback=data.fld_feedback,
            fld_created_by=data.fld_created_by,
        )
        self.db.add(interview)
        self.db.flush()
        self._emit_interview_notifications(
            interview,
            notif_type="interview_scheduled",
            title="Interview scheduled",
        )
        self.db.commit()
        self.db.refresh(interview)
        self._sync_board_for_interview(interview)
        return interview

    def update(self, interview_id: str, data: InterviewUpdate) -> Interview | None:
        interview = self.get(interview_id)
        if not interview:
            return None
        old_status = interview.fld_status
        old_scheduled_at = interview.fld_scheduled_at
        dump = data.model_dump(exclude_unset=True)
        for field, value in dump.items():
            setattr(interview, field, value)
        interview.fld_updated_at = datetime.now(timezone.utc)
        self.db.flush()
        status_changed = "fld_status" in dump and interview.fld_status != old_status
        sched_changed = "fld_scheduled_at" in dump and interview.fld_scheduled_at != old_scheduled_at
        if status_changed or sched_changed:
            self._emit_interview_notifications(
                interview,
                notif_type="interview_updated",
                title="Interview updated",
            )
        self.db.commit()
        self.db.refresh(interview)
        self._sync_board_for_interview(interview)
        return interview

    def _sync_board_for_interview(self, interview: Interview) -> None:
        if not interview.fld_job_id or not interview.fld_candidate_id:
            return

        status_key = (interview.fld_status or "").strip().lower()
        result_key = (interview.fld_result or "").strip().lower()

        to_stage: str | None = None
        if status_key == "scheduled":
            to_stage = "InProgress"
        elif status_key == "completed" and result_key == "pass":
            # Ensure the candidate is at least tracked on the board for this job.
            # We keep them visible in-progress; further progression is handled by the pipeline moves.
            to_stage = "InProgress"
        elif status_key == "completed" and result_key == "fail":
            to_stage = "Dropout"

        if not to_stage:
            return

        JobService(self.db).ensure_submission_and_move_stage(
            job_id=interview.fld_job_id,
            candidate_id=interview.fld_candidate_id,
            to_stage=to_stage,
            actor_id=interview.fld_created_by,
        )

    def delete(self, interview_id: str) -> bool:
        interview = self.get(interview_id)
        if not interview:
            return False
        self.db.delete(interview)
        self.db.commit()
        return True
