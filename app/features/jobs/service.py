from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, or_, text
from sqlalchemy.orm import Session

from app.features.candidates.models import Candidate, CandidateSkill
from app.features.companies.models import Company, CompanyActivity
from app.features.jobs.realtime import board_ws_hub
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
from app.features.users.models import UserAccount
from app.features.users.models import RoleAccess
from app.features.jobs.schemas import (
    CandidateSubmissionCreate,
    CandidateSubmissionUpdate,
    JobActivityCreate,
    JobActivityUpdate,
    JobCreate,
    JobDocumentCreate,
    JobDocumentUpdate,
    JobNoteCreate,
    JobNoteUpdate,
    JobStageCreate,
    JobStageUpdate,
    JobTagCreate,
    JobTagMappingCreate,
    JobTagMappingUpdate,
    JobTagUpdate,
    JobUpdate,
)
from app.features.settings.models import GlobalPipelineStage, SystemSetting


class JobService:
    def __init__(self, db: Session):
        self.db = db

    def seed_if_empty(self) -> None:
        count = self.db.query(func.count(Job.fld_id)).filter(Job.fld_is_deleted.is_(False)).scalar() or 0
        if count > 0:
            return
        company_id = self.db.execute(
            text("select fld_id from tbl_companies where coalesce(fld_is_deleted,false)=false order by fld_created_at asc limit 1")
        ).scalar()
        now = datetime.now(timezone.utc)
        titles = [
            "Backend Engineer",
            "Frontend Engineer",
            "Fullstack Engineer",
            "QA Automation Engineer",
            "DevOps Engineer",
            "Data Engineer",
            "Product Manager",
            "UI UX Designer",
            "Business Analyst",
            "SRE Engineer",
            "Technical Lead",
            "Mobile Developer",
        ]
        locations = ["Bengaluru", "Hyderabad", "Pune", "Mumbai", "Chennai", "Delhi"]
        work_modes = ["onsite", "remote", "hybrid"]
        employment_types = ["full-time", "contract", "part-time"]
        priorities = ["low", "medium", "high", "critical"]
        seed_rows: list[Job] = []
        for idx, title in enumerate(titles, start=1):
            seed_rows.append(
                Job(
                    fld_company_id=company_id,
                    fld_job_title=title,
                    fld_job_code=self._next_job_code(),
                    fld_job_description=f"Seeded sample role for {title}.",
                    fld_required_skills="Python, React, SQL, Communication",
                    fld_preferred_skills="Cloud, Testing, Agile",
                    fld_location=f"{locations[(idx - 1) % len(locations)]}, {locations[idx % len(locations)]}",
                    fld_work_mode=work_modes[(idx - 1) % len(work_modes)],
                    fld_employment_type=employment_types[(idx - 1) % len(employment_types)],
                    fld_no_of_positions=2 + (idx % 3),
                    fld_open_positions=1 + (idx % 2),
                    fld_priority=priorities[(idx - 1) % len(priorities)],
                    fld_status="open" if idx % 5 else "on hold",
                    fld_created_at=now,
                    fld_updated_at=now,
                    fld_is_deleted=False,
                )
            )
        for row in seed_rows:
            self.db.add(row)
        self.db.commit()

        candidate_ids = [
            str(x[0])
            for x in self.db.query(Candidate.fld_id)
            .filter(Candidate.fld_is_deleted.is_(False))
            .order_by(Candidate.fld_created_at.desc())
            .limit(30)
            .all()
        ]
        created_jobs = self.db.query(Job).filter(Job.fld_is_deleted.is_(False)).order_by(Job.fld_created_at.asc()).all()
        for j_idx, job in enumerate(created_jobs[:10]):
            for c_idx in range(0, min(3, len(candidate_ids))):
                candidate_id = candidate_ids[(j_idx + c_idx) % len(candidate_ids)] if candidate_ids else None
                if not candidate_id:
                    continue
                exists = (
                    self.db.query(CandidateSubmission)
                    .filter(
                        CandidateSubmission.fld_is_deleted.is_(False),
                        CandidateSubmission.fld_job_id == job.fld_id,
                        CandidateSubmission.fld_candidate_id == candidate_id,
                    )
                    .first()
                )
                if exists:
                    continue
                self.db.add(
                    CandidateSubmission(
                        fld_job_id=job.fld_id,
                        fld_candidate_id=candidate_id,
                        fld_status=self.board_stages(str(job.fld_id))[c_idx % 3],
                        fld_submitted_to="Recruitment Team",
                        fld_feedback='{"levels":[]}',
                        fld_submission_date=now,
                        fld_created_at=now,
                        fld_updated_at=now,
                        fld_is_deleted=False,
                    )
                )
        self.db.commit()

    def _get_setting(self, key: str, default: str) -> str:
        row = self.db.query(SystemSetting).filter(SystemSetting.fld_key == key).first()
        return (row.fld_value or default) if row else default

    def _next_job_code(self) -> str:
        prefix = self._get_setting("job_id_prefix", "JB").upper().strip() or "JB"
        try:
            digits = int(self._get_setting("job_id_digits", "4"))
        except ValueError:
            digits = 4
        separator = f"{prefix}-"
        rows = (
            self.db.query(Job.fld_job_code)
            .filter(Job.fld_is_deleted.is_(False), Job.fld_job_code.isnot(None))
            .all()
        )
        max_num = 0
        for (code,) in rows:
            if not code:
                continue
            code = str(code).strip().upper()
            if not code.startswith(separator):
                continue
            suffix = code[len(separator):]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
        return f"{separator}{max_num + 1:0{digits}d}"

    def list(
        self,
        search: str | None,
        company_id: str | None,
        location: str | None,
        work_mode: str | None,
        employment_type: str | None,
        priority: str | None,
        status: str | None,
        sort_by: str | None,
        sort_order: str | None,
        limit: int,
        offset: int,
        assigned_recruiter_id: str | None = None,
        my_team_manager_id: str | None = None,
        my_team_recruiter_ids: list[str] | None = None,
    ) -> tuple[list[Job], int]:
        self.seed_if_empty()
        stmt = self.db.query(Job).filter(Job.fld_is_deleted.is_(False))
        if search:
            like = f"%{search.lower()}%"
            stmt = stmt.filter(func.lower(func.coalesce(Job.fld_job_title, "")).like(like))
        if company_id:
            stmt = stmt.filter(Job.fld_company_id == company_id)
        if location:
            stmt = stmt.filter(func.lower(func.coalesce(Job.fld_location, "")).like(f"%{location.lower()}%"))
        if work_mode:
            stmt = stmt.filter(func.lower(func.coalesce(Job.fld_work_mode, "")) == work_mode.lower())
        if employment_type:
            stmt = stmt.filter(func.lower(func.coalesce(Job.fld_employment_type, "")) == employment_type.lower())
        if priority:
            stmt = stmt.filter(func.lower(func.coalesce(Job.fld_priority, "")) == priority.lower())
        if status:
            stmt = stmt.filter(func.lower(func.coalesce(Job.fld_status, "")) == status.lower())
        if my_team_manager_id or my_team_recruiter_ids:
            recruiter_ids = list(my_team_recruiter_ids or [])
            parts = []
            if my_team_manager_id:
                parts.append(Job.fld_account_manager_id == my_team_manager_id)
            if recruiter_ids:
                parts.append(Job.fld_assigned_recruiter_id.in_(recruiter_ids))
            if parts:
                stmt = stmt.filter(or_(*parts))
        if assigned_recruiter_id:
            stmt = stmt.filter(Job.fld_assigned_recruiter_id == assigned_recruiter_id)
        total = stmt.count()
        sort_map = {
            "fld_job_code": Job.fld_job_code,
            "fld_job_title": Job.fld_job_title,
            "fld_status": Job.fld_status,
            "fld_priority": Job.fld_priority,
            "fld_created_at": Job.fld_created_at,
        }
        column = sort_map.get((sort_by or "").strip(), Job.fld_created_at)
        desc = (sort_order or "desc").lower() != "asc"
        order_expr = column.desc() if desc else column.asc()
        items = stmt.order_by(order_expr, Job.fld_created_at.desc()).offset(offset).limit(limit).all()
        return items, total

    def get(self, job_id):
        return self.db.query(Job).filter(Job.fld_id == job_id, Job.fld_is_deleted.is_(False)).first()

    def create(self, body: JobCreate, actor_id: UUID | None = None, *, autocommit: bool = True) -> Job:
        now = datetime.now(timezone.utc)
        payload = body.model_dump()
        payload["fld_job_code"] = self._next_job_code()
        job = Job(**payload)
        job.fld_created_at = now
        job.fld_updated_at = now
        job.fld_is_deleted = False
        self.db.add(job)
        self.db.flush()

        # Auto-copy global pipeline stages to this job
        global_stages = (
            self.db.query(GlobalPipelineStage)
            .order_by(GlobalPipelineStage.fld_stage_order.asc())
            .all()
        )
        for gs in global_stages:
            self.db.add(
                JobStage(
                    fld_job_id=job.fld_id,
                    fld_stage_name=gs.fld_stage_name,
                    fld_stage_order=gs.fld_stage_order,
                    fld_is_default=gs.fld_is_mandatory,
                    fld_created_at=now,
                    fld_updated_at=now,
                    fld_is_deleted=False,
                )
            )

        # Auto-create "Job Created" activity
        self.db.add(
            JobActivity(
                fld_job_id=job.fld_id,
                fld_action="Job Created",
                fld_description=f'Job "{job.fld_job_title or job.fld_job_code}" was created',
                fld_created_by=actor_id,
                fld_created_at=now,
                fld_updated_at=now,
                fld_is_deleted=False,
            )
        )

        # Mirror key job events into Company Activity timeline
        if getattr(job, "fld_company_id", None):
            self.db.add(
                CompanyActivity(
                    fld_company_id=job.fld_company_id,
                    fld_action="Job Created",
                    fld_description=f'Job "{job.fld_job_title or job.fld_job_code}" was created',
                    fld_created_by=actor_id,
                    fld_created_at=now,
                    fld_updated_at=now,
                    fld_is_deleted=False,
                )
            )

        if autocommit:
            self.db.commit()
        else:
            self.db.flush()
        self.db.refresh(job)
        return job

    def update(self, job: Job, body: JobUpdate, actor_id: UUID | None = None) -> Job:
        data = body.model_dump(exclude_unset=True)
        now = datetime.now(timezone.utc)

        # Track changes for auto-activity
        tracked_fields = {
            "fld_status": ("Status Changed", lambda old, new: f"{old or '—'} → {new or '—'}"),
            "fld_priority": ("Priority Changed", lambda old, new: f"{old or '—'} → {new or '—'}"),
            "fld_job_title": ("Title Changed", lambda old, new: f'Renamed to "{new}"'),
        }
        activity_entries: list[tuple[str, str]] = []
        for field, (action, desc_fn) in tracked_fields.items():
            if field in data:
                old_val = getattr(job, field, None)
                new_val = data[field]
                if old_val != new_val:
                    activity_entries.append((action, desc_fn(old_val, new_val)))

        for k, v in data.items():
            setattr(job, k, v)
        job.fld_updated_at = now

        for action, description in activity_entries:
            self.db.add(
                JobActivity(
                    fld_job_id=job.fld_id,
                    fld_action=action,
                    fld_description=description,
                    fld_created_by=actor_id,
                    fld_created_at=now,
                    fld_updated_at=now,
                    fld_is_deleted=False,
                )
            )
            if getattr(job, "fld_company_id", None):
                self.db.add(
                    CompanyActivity(
                        fld_company_id=job.fld_company_id,
                        fld_action=action,
                        fld_description=f'Job "{job.fld_job_title or job.fld_job_code}": {description}',
                        fld_created_by=actor_id,
                        fld_created_at=now,
                        fld_updated_at=now,
                        fld_is_deleted=False,
                    )
                )

        self.db.commit()
        self.db.refresh(job)
        return job

    def delete(self, job: Job) -> None:
        job.fld_is_deleted = True
        job.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()

    def _list_entities(
        self,
        model,
        job_id: str | None,
        search: str | None,
        sort_column,
        limit: int,
        offset: int,
        status: str | None = None,
    ):
        stmt = self.db.query(model).filter(model.fld_is_deleted.is_(False))
        if hasattr(model, "fld_job_id") and job_id:
            stmt = stmt.filter(model.fld_job_id == job_id)
        if search:
            like = f"%{search.lower()}%"
            text_columns = []
            for col_name in ("fld_stage_name", "fld_action", "fld_note", "fld_document_type", "fld_feedback", "fld_submitted_to"):
                if hasattr(model, col_name):
                    text_columns.append(func.lower(func.coalesce(getattr(model, col_name), "")).like(like))
            if text_columns:
                stmt = stmt.filter(or_(*text_columns))
        if status and hasattr(model, "fld_status"):
            stmt = stmt.filter(func.lower(func.coalesce(model.fld_status, "")) == status.lower())
        total = stmt.count()
        items = stmt.order_by(sort_column.desc()).offset(offset).limit(limit).all()
        return items, total

    def _create_entity(self, model, body):
        now = datetime.now(timezone.utc)
        row = model(**body.model_dump())
        row.fld_created_at = now
        row.fld_updated_at = now
        if hasattr(row, "fld_is_deleted"):
            row.fld_is_deleted = False
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def _update_entity(self, row, body):
        for k, v in body.model_dump(exclude_unset=True).items():
            setattr(row, k, v)
        if hasattr(row, "fld_updated_at"):
            row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(row)
        return row

    def _soft_delete_entity(self, row):
        row.fld_is_deleted = True
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()

    # stages
    def list_stages(self, job_id: str | None, search: str | None, limit: int, offset: int):
        stmt = self.db.query(JobStage).filter(JobStage.fld_is_deleted.is_(False))
        if job_id:
            stmt = stmt.filter(JobStage.fld_job_id == job_id)
        if search:
            stmt = stmt.filter(func.lower(func.coalesce(JobStage.fld_stage_name, "")).like(f"%{search.lower()}%"))
        total = stmt.count()
        items = stmt.order_by(JobStage.fld_stage_order.asc(), JobStage.fld_created_at.desc()).offset(offset).limit(limit).all()
        return items, total

    def get_stage(self, stage_id: str):
        return self.db.query(JobStage).filter(JobStage.fld_id == stage_id, JobStage.fld_is_deleted.is_(False)).first()

    def create_stage(self, body: JobStageCreate):
        return self._create_entity(JobStage, body)

    def update_stage(self, row: JobStage, body: JobStageUpdate):
        return self._update_entity(row, body)

    def delete_stage(self, row: JobStage):
        self._soft_delete_entity(row)

    # submissions
    def list_submissions(self, job_id: str | None, status: str | None, search: str | None, limit: int, offset: int):
        stmt = self.db.query(CandidateSubmission).filter(CandidateSubmission.fld_is_deleted.is_(False))
        if job_id:
            stmt = stmt.filter(CandidateSubmission.fld_job_id == job_id)
        if status:
            stmt = stmt.filter(func.lower(func.coalesce(CandidateSubmission.fld_status, "")) == status.lower())
        if search:
            like = f"%{search.lower()}%"
            stmt = stmt.filter(
                or_(
                    func.lower(func.coalesce(CandidateSubmission.fld_submitted_to, "")).like(like),
                    func.lower(func.coalesce(CandidateSubmission.fld_feedback, "")).like(like),
                )
            )
        total = stmt.count()
        items = (
            stmt.order_by(CandidateSubmission.fld_submission_date.desc().nullslast(), CandidateSubmission.fld_created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return items, total

    def get_submission(self, submission_id: str):
        return (
            self.db.query(CandidateSubmission)
            .filter(CandidateSubmission.fld_id == submission_id, CandidateSubmission.fld_is_deleted.is_(False))
            .first()
        )

    def create_submission(self, body: CandidateSubmissionCreate):
        return self._create_entity(CandidateSubmission, body)

    def update_submission(self, row: CandidateSubmission, body: CandidateSubmissionUpdate):
        return self._update_entity(row, body)

    def delete_submission(self, row: CandidateSubmission):
        self._soft_delete_entity(row)

    def ensure_submission_and_move_stage(
        self,
        *,
        job_id: UUID,
        candidate_id: UUID,
        to_stage: str,
        actor_id: UUID | None = None,
    ) -> CandidateSubmission:
        """
        Ensure a CandidateSubmission exists for (candidate, job) and move it to a stage.

        This method also mirrors the API behavior by writing JobActivity (stage_moved)
        and broadcasting board websocket events so Boards refresh in real time.
        """
        now = datetime.now(timezone.utc)
        desired_raw = (to_stage or "").strip()
        if not desired_raw:
            raise ValueError("to_stage is required")

        # Align with this job's actual board columns to ensure visibility.
        stages = self.board_stages(str(job_id))
        desired = desired_raw
        if desired not in stages:
            # Prefer common canonical stages if present, otherwise fall back to first column.
            desired_key = desired_raw.lower().replace(" ", "")
            if desired_key == "inprogress" and "In Progress" in stages:
                desired = "In Progress"
            elif desired_key in {"drop", "dropout"} and "Drop" in stages:
                desired = "Drop"
            else:
                desired = stages[0] if stages else desired_raw

        sub = (
            self.db.query(CandidateSubmission)
            .filter(
                CandidateSubmission.fld_is_deleted.is_(False),
                CandidateSubmission.fld_job_id == job_id,
                CandidateSubmission.fld_candidate_id == candidate_id,
            )
            .order_by(CandidateSubmission.fld_updated_at.desc(), CandidateSubmission.fld_created_at.desc())
            .first()
        )

        created = False
        if not sub:
            created = True
            sub = CandidateSubmission(
                fld_job_id=job_id,
                fld_candidate_id=candidate_id,
                fld_submitted_by=actor_id,
                fld_submission_date=now,
                fld_status=desired,
                fld_is_deleted=False,
                fld_created_at=now,
                fld_updated_at=now,
            )
            self.db.add(sub)
            self.db.commit()
            self.db.refresh(sub)

        prev_status = (sub.fld_status or "").strip() or None
        if not created and prev_status and prev_status.lower() == desired.lower():
            return sub
        if not created:
            sub.fld_status = desired
            sub.fld_updated_at = now
            self.db.commit()
            self.db.refresh(sub)

        actor_name = "System"
        if actor_id:
            actor = (
                self.db.query(UserAccount)
                .filter(UserAccount.fld_is_deleted.is_(False), UserAccount.fld_id == actor_id)
                .first()
            )
            if actor:
                actor_name = f"{actor.fld_firstname or ''} {actor.fld_lastname or ''}".strip() or actor_name

        from_stage = prev_status or "Unknown"
        self.create_activity(
            JobActivityCreate(
                fld_job_id=sub.fld_job_id,
                fld_action="stage_moved",
                fld_description=f"Candidate submission moved from {from_stage} to {desired} by {actor_name}",
                fld_created_by=actor_id,
            )
        )
        board_ws_hub.broadcast_sync(
            str(sub.fld_job_id),
            {
                "type": "submission_moved",
                "job_id": str(sub.fld_job_id),
                "submission_id": str(sub.fld_id),
                "from_stage": prev_status,
                "to_stage": desired,
            },
        )
        return sub

    def assign_candidate_to_job(
        self,
        *,
        job_id: UUID,
        candidate_id: UUID,
        actor_id: UUID | None,
    ) -> CandidateSubmission:
        """
        Idempotently create a CandidateSubmission for (candidate, job) and place it
        into the job's first board column (so it appears on the pipeline).
        """
        first_stage = self.board_stages(str(job_id))[0]
        return self.ensure_submission_and_move_stage(
            job_id=job_id,
            candidate_id=candidate_id,
            to_stage=first_stage,
            actor_id=actor_id,
        )

    # activity
    def list_activity(self, job_id: str | None, search: str | None, limit: int, offset: int):
        return self._list_entities(JobActivity, job_id, search, JobActivity.fld_created_at, limit, offset)

    def get_activity(self, row_id: str):
        return self.db.query(JobActivity).filter(JobActivity.fld_id == row_id, JobActivity.fld_is_deleted.is_(False)).first()

    def create_activity(self, body: JobActivityCreate):
        return self._create_entity(JobActivity, body)

    def update_activity(self, row: JobActivity, body: JobActivityUpdate):
        return self._update_entity(row, body)

    def delete_activity(self, row: JobActivity):
        self._soft_delete_entity(row)

    # notes
    def list_notes(self, job_id: str | None, search: str | None, limit: int, offset: int):
        return self._list_entities(JobNote, job_id, search, JobNote.fld_created_at, limit, offset)

    def get_note(self, row_id: str):
        return self.db.query(JobNote).filter(JobNote.fld_id == row_id, JobNote.fld_is_deleted.is_(False)).first()

    def create_note(self, body: JobNoteCreate):
        return self._create_entity(JobNote, body)

    def update_note(self, row: JobNote, body: JobNoteUpdate):
        return self._update_entity(row, body)

    def delete_note(self, row: JobNote):
        self._soft_delete_entity(row)

    # documents
    def list_documents(self, job_id: str | None, search: str | None, limit: int, offset: int):
        return self._list_entities(JobDocument, job_id, search, JobDocument.fld_created_at, limit, offset)

    def get_document(self, row_id: str):
        return self.db.query(JobDocument).filter(JobDocument.fld_id == row_id, JobDocument.fld_is_deleted.is_(False)).first()

    def create_document(self, body: JobDocumentCreate):
        return self._create_entity(JobDocument, body)

    def update_document(self, row: JobDocument, body: JobDocumentUpdate):
        return self._update_entity(row, body)

    def delete_document(self, row: JobDocument):
        self._soft_delete_entity(row)

    # tags
    def list_tags(self, search: str | None, limit: int, offset: int):
        stmt = self.db.query(JobTag)
        if search:
            stmt = stmt.filter(func.lower(func.coalesce(JobTag.fld_tag_name, "")).like(f"%{search.lower()}%"))
        total = stmt.count()
        items = stmt.order_by(JobTag.fld_tag_name.asc()).offset(offset).limit(limit).all()
        return items, total

    def get_tag(self, tag_id: str):
        return self.db.query(JobTag).filter(JobTag.fld_id == tag_id).first()

    def create_tag(self, body: JobTagCreate):
        row = JobTag(**body.model_dump())
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def update_tag(self, row: JobTag, body: JobTagUpdate):
        for k, v in body.model_dump(exclude_unset=True).items():
            setattr(row, k, v)
        self.db.commit()
        self.db.refresh(row)
        return row

    def delete_tag(self, row: JobTag):
        self.db.query(JobTagMapping).filter(JobTagMapping.fld_tag_id == row.fld_id).delete()
        self.db.delete(row)
        self.db.commit()

    # tag mapping
    def list_tag_mapping(self, job_id: str | None, limit: int, offset: int):
        stmt = self.db.query(JobTagMapping)
        if job_id:
            stmt = stmt.filter(JobTagMapping.fld_job_id == job_id)
        total = stmt.count()
        items = stmt.order_by(JobTagMapping.fld_id.desc()).offset(offset).limit(limit).all()
        return items, total

    def get_tag_mapping(self, row_id: str):
        return self.db.query(JobTagMapping).filter(JobTagMapping.fld_id == row_id).first()

    def create_tag_mapping(self, body: JobTagMappingCreate):
        row = JobTagMapping(**body.model_dump())
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def update_tag_mapping(self, row: JobTagMapping, body: JobTagMappingUpdate):
        for k, v in body.model_dump(exclude_unset=True).items():
            setattr(row, k, v)
        self.db.commit()
        self.db.refresh(row)
        return row

    def delete_tag_mapping(self, row: JobTagMapping):
        self.db.delete(row)
        self.db.commit()

    # board
    def board_stages(self, job_id: str) -> list[str]:
        rows = (
            self.db.query(JobStage)
            .filter(
                JobStage.fld_is_deleted.is_(False),
                JobStage.fld_job_id == job_id,
            )
            .order_by(JobStage.fld_stage_order.asc(), JobStage.fld_created_at.asc())
            .all()
        )
        names = [str((r.fld_stage_name or "").strip()) for r in rows if (r.fld_stage_name or "").strip()]
        if names:
            return names
        return ["Sourced", "Screened", "In Progress", "Hold", "Offered", "Onboarded", "Drop"]

    def board_snapshot(self, job_id: str):
        stage_names = self.board_stages(job_id)
        stage_map: dict[str, list[dict]] = {name: [] for name in stage_names}

        subs = (
            self.db.query(CandidateSubmission, Candidate, UserAccount)
            .join(
                Candidate,
                Candidate.fld_id == CandidateSubmission.fld_candidate_id,
            )
            .outerjoin(
                UserAccount,
                UserAccount.fld_id == CandidateSubmission.fld_submitted_by,
            )
            .filter(
                CandidateSubmission.fld_is_deleted.is_(False),
                CandidateSubmission.fld_job_id == job_id,
                Candidate.fld_is_deleted.is_(False),
            )
            .order_by(CandidateSubmission.fld_updated_at.desc(), CandidateSubmission.fld_created_at.desc())
            .all()
        )

        candidate_ids = [row[0].fld_candidate_id for row in subs if row[0].fld_candidate_id]
        skills_map: dict[str, list[str]] = {}
        if candidate_ids:
            skill_rows = (
                self.db.query(CandidateSkill)
                .filter(
                    CandidateSkill.fld_is_deleted.is_(False),
                    CandidateSkill.fld_candidate_id.in_(candidate_ids),
                )
                .order_by(CandidateSkill.fld_created_at.asc())
                .all()
            )
            for sk in skill_rows:
                if not sk.fld_candidate_id:
                    continue
                cid = str(sk.fld_candidate_id)
                if cid not in skills_map:
                    skills_map[cid] = []
                if sk.fld_skill_name and sk.fld_skill_name not in skills_map[cid]:
                    skills_map[cid].append(sk.fld_skill_name)

        for submission, candidate, recruiter in subs:
            status = (submission.fld_status or "").strip()
            stage_name = status if status in stage_map else stage_names[0]
            recruiter_name = None
            if recruiter:
                recruiter_name = f"{recruiter.fld_firstname} {recruiter.fld_lastname}".strip()

            full_name = f"{candidate.fld_first_name or ''} {candidate.fld_last_name or ''}".strip() or "—"
            stage_map[stage_name].append(
                {
                    "submission_id": submission.fld_id,
                    "candidate_id": candidate.fld_id,
                    "name": full_name,
                    "experience": float(candidate.fld_total_experience) if candidate.fld_total_experience is not None else None,
                    "current_designation": candidate.fld_current_designation,
                    "key_skills": skills_map.get(str(candidate.fld_id), [])[:5],
                    "recruiter_name": recruiter_name,
                    "location": candidate.fld_current_location,
                    "status": submission.fld_status,
                    "feedback": submission.fld_feedback,
                    "last_updated_at": submission.fld_updated_at or submission.fld_created_at,
                }
            )

        stages = []
        for name in stage_names:
            cards = stage_map.get(name, [])
            stages.append({"stage_name": name, "count": len(cards), "candidates": cards})
        return stages

    def list_user_options(self, role_name: str | None):
        stmt = self.db.query(UserAccount).filter(
            UserAccount.fld_is_deleted.is_(False),
            UserAccount.fld_is_active.is_(True),
        )
        if role_name:
            stmt = stmt.join(RoleAccess, RoleAccess.fld_role_id == UserAccount.fld_role_id).filter(
                func.lower(func.coalesce(RoleAccess.fld_role_name, "")) == role_name.lower()
            )
        rows = stmt.order_by(UserAccount.fld_firstname.asc(), UserAccount.fld_lastname.asc()).all()
        return [
            {
                "id": str(u.fld_id),
                "name": f"{u.fld_firstname} {u.fld_lastname}".strip(),
                "email": u.fld_email,
                "role": u.role.fld_role_name if u.role else "",
            }
            for u in rows
        ]

    def job_display_meta(self, company_id: str | None):
        if not company_id:
            return None, None
        company = (
            self.db.query(Company)
            .filter(Company.fld_is_deleted.is_(False), Company.fld_id == company_id)
            .first()
        )
        if not company:
            return None, None
        return company.fld_display_name or company.fld_company_name, company.fld_industry
