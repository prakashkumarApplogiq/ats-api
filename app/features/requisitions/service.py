from __future__ import annotations

import json
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.features.requisitions.models import Requisition
from app.features.settings.models import SystemSetting


class RequisitionSubmitError(Exception):
    def __init__(self, code: str, message: str = ""):
        self.code = code
        self.message = message or code
        super().__init__(self.message)


class RequisitionService:
    def __init__(self, db: Session):
        self.db = db

    def _get_setting(self, key: str, default: str) -> str:
        row = self.db.query(SystemSetting).filter(SystemSetting.fld_key == key).first()
        return (row.fld_value or default) if row else default

    def _req_code_suffix_num(self, code: str | None, prefix: str) -> int | None:
        raw = str(code or "").strip().upper()
        if not raw.startswith(prefix):
            return None
        suffix = raw[len(prefix) :]
        if suffix.isdigit():
            return int(suffix)
        return None

    def _max_req_code_num(self, prefix: str) -> int:
        max_num = 0
        # Include soft-deleted rows — fld_req_code has a DB-wide unique constraint.
        rows = self.db.query(Requisition.fld_req_code).all()
        for (code,) in rows:
            n = self._req_code_suffix_num(code, prefix)
            if n is not None:
                max_num = max(max_num, n)
        for obj in list(self.db.new):
            if isinstance(obj, Requisition):
                n = self._req_code_suffix_num(obj.fld_req_code, prefix)
                if n is not None:
                    max_num = max(max_num, n)
        return max_num

    def _next_req_code(self) -> str:
        prefix = self._get_setting("requisition_id_prefix", "RQ").upper().strip() or "RQ"
        try:
            digits = int(self._get_setting("requisition_id_digits", "4"))
        except ValueError:
            digits = 4
        max_num = self._max_req_code_num(prefix)
        return f"{prefix}{max_num + 1:0{digits}d}"

    def seed_if_empty(self) -> None:
        count = self.db.query(func.count(Requisition.fld_id)).filter(Requisition.fld_is_deleted.is_(False)).scalar() or 0
        if count > 0:
            return
        titles = [
            "Backend Engineer",
            "Frontend Engineer",
            "QA Automation Engineer",
            "DevOps Engineer",
            "Data Engineer",
            "Technical Lead",
            "Business Analyst",
            "Cloud Engineer",
            "Product Manager",
            "Cybersecurity Analyst",
        ]
        now = datetime.now(timezone.utc)
        for idx, title in enumerate(titles, start=1):
            self.db.add(
                Requisition(
                    fld_req_code=self._next_req_code(),
                    fld_job_title=title,
                    fld_industry="IT Services",
                    fld_location=["Bengaluru", "Hyderabad", "Pune", "Chennai"][idx % 4],
                    fld_employment_type="full-time",
                    fld_work_mode=["hybrid", "onsite", "remote"][idx % 3],
                    fld_no_of_openings=1 + (idx % 3),
                    fld_priority=["low", "medium", "high"][idx % 3],
                    fld_status="Pending Approval",
                    fld_is_deleted=False,
                    fld_created_at=now,
                    fld_updated_at=now,
                )
            )
        self.db.commit()

    def list(
        self,
        *,
        search: str | None = None,
        location: str | None = None,
        employment_type: str | None = None,
        work_mode: str | None = None,
        company_id: str | None = None,
        industry: str | None = None,
        priority: str | None = None,
        status: str | None = None,
        raised_by: str | None = None,
        raised_by_ids: list[str] | None = None,
        sort_by: str = "fld_created_at",
        sort_order: str = "desc",
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict], int]:
        self.seed_if_empty()
        from app.features.companies.models import Company
        from app.features.users.models import UserAccount

        q = (
            self.db.query(Requisition, Company, UserAccount)
            .outerjoin(Company, Company.fld_id == Requisition.fld_company_id)
            .outerjoin(UserAccount, UserAccount.fld_id == Requisition.fld_raised_by)
            .filter(Requisition.fld_is_deleted.is_(False))
        )
        if search:
            q = q.filter(
                Requisition.fld_job_title.ilike(f"%{search}%")
                | Requisition.fld_req_code.ilike(f"%{search}%")
            )
        if location:
            q = q.filter(Requisition.fld_location.ilike(f"%{location}%"))
        if employment_type:
            q = q.filter(Requisition.fld_employment_type == employment_type)
        if work_mode:
            q = q.filter(Requisition.fld_work_mode == work_mode)
        if company_id:
            q = q.filter(Requisition.fld_company_id == company_id)
        if industry:
            q = q.filter(Requisition.fld_industry.ilike(f"%{industry}%"))
        if priority:
            q = q.filter(func.lower(Requisition.fld_priority) == priority.lower())
        if status:
            q = q.filter(Requisition.fld_status == status)
        if raised_by:
            q = q.filter(Requisition.fld_raised_by == raised_by)
        if raised_by_ids is not None:
            if len(raised_by_ids) == 0:
                return [], 0
            q = q.filter(Requisition.fld_raised_by.in_(raised_by_ids))

        total = q.count()

        col = getattr(Requisition, sort_by, Requisition.fld_created_at)
        if sort_order == "asc":
            q = q.order_by(col.asc())
        else:
            q = q.order_by(col.desc())

        rows = q.offset(offset).limit(limit).all()
        result = []
        for req, company, user in rows:
            result.append(self._row_dict(req, company, user))
        return result, total

    def _row_dict(self, req: Requisition, company, user) -> dict:
        from app.features.jobs.models import Job

        job_code = None
        if req.fld_created_job_id:
            j = self.db.query(Job).filter(Job.fld_id == req.fld_created_job_id).first()
            job_code = j.fld_job_code if j else None
        return {
            "fld_id": req.fld_id,
            "fld_req_code": req.fld_req_code,
            "fld_job_title": req.fld_job_title,
            "fld_company_id": req.fld_company_id,
            "company_name": company.fld_company_name if company else None,
            "fld_industry": req.fld_industry,
            "fld_location": req.fld_location,
            "fld_employment_type": req.fld_employment_type,
            "fld_work_mode": req.fld_work_mode,
            "fld_no_of_openings": req.fld_no_of_openings,
            "fld_priority": req.fld_priority,
            "fld_status": req.fld_status,
            "fld_raised_by": req.fld_raised_by,
            "raised_by_name": (f"{user.fld_firstname} {user.fld_lastname}".strip() if user else None),
            "fld_approved_by": req.fld_approved_by,
            "fld_approval_notes": req.fld_approval_notes,
            "fld_job_description": req.fld_job_description,
            "fld_required_skills": req.fld_required_skills,
            "fld_preferred_skills": req.fld_preferred_skills,
            "fld_experience_min": req.fld_experience_min,
            "fld_experience_max": req.fld_experience_max,
            "fld_ctc_min": float(req.fld_ctc_min) if req.fld_ctc_min is not None else None,
            "fld_ctc_max": float(req.fld_ctc_max) if req.fld_ctc_max is not None else None,
            "fld_open_date": req.fld_open_date,
            "fld_close_date": req.fld_close_date,
            "fld_account_manager_id": req.fld_account_manager_id,
            "fld_interview_levels": req.fld_interview_levels,
            "fld_draft_notes_json": req.fld_draft_notes_json,
            "fld_draft_docs_json": req.fld_draft_docs_json,
            "fld_created_job_id": req.fld_created_job_id,
            "created_job_code": job_code,
            "fld_created_at": req.fld_created_at,
            "fld_updated_at": req.fld_updated_at,
        }

    def get(self, req_id: str) -> Requisition | None:
        return (
            self.db.query(Requisition)
            .filter(Requisition.fld_id == req_id, Requisition.fld_is_deleted.is_(False))
            .first()
        )

    def create(self, data: dict, raised_by_id: str | None, *, initial_status: str = "Draft") -> dict:
        req = Requisition(
            fld_req_code=self._next_req_code(),
            fld_raised_by=raised_by_id,
            fld_status=initial_status,
            **data,
        )
        self.db.add(req)
        self.db.commit()
        self.db.refresh(req)
        return self._enrich(req)

    def update(self, req_id: str, data: dict) -> dict | None:
        req = self.get(req_id)
        if not req:
            return None
        for k, v in data.items():
            if v is not None:
                setattr(req, k, v)
        req.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(req)
        return self._enrich(req)

    def submit(self, req_id: str, user_id: str, role_name: str) -> dict:
        req = self.get(req_id)
        if not req:
            raise RequisitionSubmitError("not_found", "Requisition not found")
        if req.fld_status != "Draft":
            raise RequisitionSubmitError("bad_status", "Only Draft requisitions can be submitted for approval")
        uid = UUID(user_id)
        if role_name == "Recruiter" and req.fld_raised_by != uid:
            raise RequisitionSubmitError("forbidden", "You can only submit your own requisitions")
        req.fld_status = "Pending Approval"
        req.fld_updated_at = datetime.now(timezone.utc)
        self.db.flush()
        try:
            from app.features.notifications.service import NotificationService
            from app.features.users.models import UserAccount

            ns = NotificationService(self.db)
            rid = str(req.fld_id)
            link = f"/my-team?tab=requisitions&focus={rid}"
            title = f"Requisition submitted: {req.fld_req_code}"
            recipients: set[UUID] = set(NotificationService.admin_user_ids(self.db))
            if req.fld_raised_by:
                raiser = self.db.query(UserAccount).filter(UserAccount.fld_id == req.fld_raised_by).first()
                if raiser and raiser.fld_manager_id:
                    recipients.add(raiser.fld_manager_id)
            ns.emit_bulk(
                list(recipients),
                notif_type="requisition_submitted",
                title=title,
                message=(req.fld_job_title or "")[:200],
                entity="requisition",
                entity_id=rid,
                link=link,
            )
        except Exception:
            pass
        self.db.commit()
        self.db.refresh(req)
        return self._enrich(req)

    @staticmethod
    def _norm_token(s: str | None) -> str | None:
        if not s:
            return None
        return s.strip().lower().replace("_", "-")

    @staticmethod
    def _norm_priority(s: str | None) -> str | None:
        if not s:
            return "medium"
        return s.strip().lower()

    @staticmethod
    def _safe_note_list(raw: str | None) -> list[str]:
        if not raw:
            return []
        try:
            v = json.loads(raw)
            if isinstance(v, list):
                return [str(x) for x in v if str(x).strip()]
        except (json.JSONDecodeError, TypeError):
            pass
        return []

    @staticmethod
    def _safe_doc_list(raw: str | None) -> list[dict]:
        if not raw:
            return []
        try:
            v = json.loads(raw)
            if not isinstance(v, list):
                return []
            out: list[dict] = []
            for item in v:
                if isinstance(item, dict):
                    t = str(item.get("type", "") or "").strip()
                    u = str(item.get("url", "") or "").strip()
                    if t or u:
                        out.append({"type": t, "url": u})
        except (json.JSONDecodeError, TypeError):
            return []
        return out

    def approve(self, req_id: str, approved_by_id: str, notes: str | None) -> dict | None:
        from app.features.jobs.models import Job, JobDocument, JobNote
        from app.features.jobs.schemas import JobCreate
        from app.features.jobs.service import JobService

        req = self.get(req_id)
        if not req:
            return None
        if req.fld_created_job_id and req.fld_status == "Approved":
            return self._enrich(req)
        if req.fld_status != "Pending Approval":
            return None

        now = datetime.now(timezone.utc)
        approver_uuid = UUID(approved_by_id)
        openings = int(req.fld_no_of_openings or 1)
        loc = (req.fld_location or "")[:150] or None
        levels = (req.fld_interview_levels or "").strip() or None

        job_body = JobCreate(
            fld_company_id=req.fld_company_id,
            fld_job_title=req.fld_job_title or "Untitled",
            fld_job_description=req.fld_job_description,
            fld_required_skills=req.fld_required_skills,
            fld_preferred_skills=req.fld_preferred_skills,
            fld_experience_min=req.fld_experience_min,
            fld_experience_max=req.fld_experience_max,
            fld_ctc_min=float(req.fld_ctc_min) if req.fld_ctc_min is not None else None,
            fld_ctc_max=float(req.fld_ctc_max) if req.fld_ctc_max is not None else None,
            fld_location=loc,
            fld_work_mode=self._norm_token(req.fld_work_mode),
            fld_employment_type=self._norm_token(req.fld_employment_type),
            fld_no_of_positions=openings,
            fld_open_positions=openings,
            fld_priority=self._norm_priority(req.fld_priority),
            fld_status="open",
            fld_open_date=req.fld_open_date,
            fld_close_date=req.fld_close_date,
            fld_account_manager_id=req.fld_account_manager_id,
            fld_assigned_recruiter_id=req.fld_raised_by,
            fld_notes=None,
            fld_interview_levels=levels,
            fld_created_by=approver_uuid,
        )

        try:
            job = JobService(self.db).create(job_body, actor_id=approver_uuid, autocommit=False)

            for text in self._safe_note_list(req.fld_draft_notes_json):
                self.db.add(
                    JobNote(
                        fld_job_id=job.fld_id,
                        fld_note=text,
                        fld_created_by=approver_uuid,
                        fld_created_at=now,
                        fld_updated_at=now,
                        fld_is_deleted=False,
                    )
                )
            for d in self._safe_doc_list(req.fld_draft_docs_json):
                self.db.add(
                    JobDocument(
                        fld_job_id=job.fld_id,
                        fld_document_type=d.get("type") or None,
                        fld_file_url=d.get("url") or None,
                        fld_created_at=now,
                        fld_updated_at=now,
                        fld_is_deleted=False,
                    )
                )

            req.fld_status = "Approved"
            req.fld_approved_by = approver_uuid
            req.fld_approval_notes = notes
            req.fld_created_job_id = job.fld_id
            req.fld_updated_at = now
            self.db.flush()
            try:
                from app.features.notifications.service import NotificationService

                if req.fld_raised_by:
                    ns = NotificationService(self.db)
                    rid = str(req.fld_id)
                    job_link = (
                        f"/jobs/{req.fld_created_job_id}/candidates"
                        if req.fld_created_job_id
                        else f"/my-team?tab=requisitions&focus={rid}"
                    )
                    ns.emit(
                        user_id=req.fld_raised_by,
                        notif_type="requisition_approved",
                        title=f"Requisition approved: {req.fld_req_code}",
                        message=(req.fld_job_title or "")[:200],
                        entity="requisition",
                        entity_id=rid,
                        link=job_link,
                    )
            except Exception:
                pass
            self.db.commit()
            self.db.refresh(req)
        except Exception:
            self.db.rollback()
            raise
        return self._enrich(req)

    def reject(self, req_id: str, approved_by_id: str, notes: str | None) -> dict | None:
        req = self.get(req_id)
        if not req:
            return None
        if req.fld_status != "Pending Approval":
            return None
        req.fld_status = "Rejected"
        req.fld_approved_by = UUID(approved_by_id)
        req.fld_approval_notes = notes
        req.fld_updated_at = datetime.now(timezone.utc)
        self.db.flush()
        try:
            from app.features.notifications.service import NotificationService

            if req.fld_raised_by:
                ns = NotificationService(self.db)
                rid = str(req.fld_id)
                ns.emit(
                    user_id=req.fld_raised_by,
                    notif_type="requisition_rejected",
                    title=f"Requisition rejected: {req.fld_req_code}",
                    message=(req.fld_job_title or "")[:200],
                    entity="requisition",
                    entity_id=rid,
                    link=f"/my-team?tab=requisitions&focus={rid}",
                )
        except Exception:
            pass
        self.db.commit()
        self.db.refresh(req)
        return self._enrich(req)

    def delete(self, req_id: str) -> bool:
        req = self.get(req_id)
        if not req:
            return False
        req.fld_is_deleted = True
        self.db.commit()
        return True

    def _enrich(self, req: Requisition) -> dict:
        from app.features.companies.models import Company
        from app.features.jobs.models import Job
        from app.features.users.models import UserAccount

        company = None
        if req.fld_company_id:
            company = self.db.query(Company).filter(Company.fld_id == req.fld_company_id).first()
        user = None
        if req.fld_raised_by:
            user = self.db.query(UserAccount).filter(UserAccount.fld_id == req.fld_raised_by).first()
        job_code = None
        if req.fld_created_job_id:
            j = self.db.query(Job).filter(Job.fld_id == req.fld_created_job_id).first()
            job_code = j.fld_job_code if j else None
        return {
            "fld_id": req.fld_id,
            "fld_req_code": req.fld_req_code,
            "fld_job_title": req.fld_job_title,
            "fld_company_id": req.fld_company_id,
            "company_name": company.fld_company_name if company else None,
            "fld_industry": req.fld_industry,
            "fld_location": req.fld_location,
            "fld_employment_type": req.fld_employment_type,
            "fld_work_mode": req.fld_work_mode,
            "fld_no_of_openings": req.fld_no_of_openings,
            "fld_priority": req.fld_priority,
            "fld_status": req.fld_status,
            "fld_raised_by": req.fld_raised_by,
            "raised_by_name": (f"{user.fld_firstname} {user.fld_lastname}".strip() if user else None),
            "fld_approved_by": req.fld_approved_by,
            "fld_approval_notes": req.fld_approval_notes,
            "fld_job_description": req.fld_job_description,
            "fld_required_skills": req.fld_required_skills,
            "fld_preferred_skills": req.fld_preferred_skills,
            "fld_experience_min": req.fld_experience_min,
            "fld_experience_max": req.fld_experience_max,
            "fld_ctc_min": float(req.fld_ctc_min) if req.fld_ctc_min is not None else None,
            "fld_ctc_max": float(req.fld_ctc_max) if req.fld_ctc_max is not None else None,
            "fld_open_date": req.fld_open_date,
            "fld_close_date": req.fld_close_date,
            "fld_account_manager_id": req.fld_account_manager_id,
            "fld_interview_levels": req.fld_interview_levels,
            "fld_draft_notes_json": req.fld_draft_notes_json,
            "fld_draft_docs_json": req.fld_draft_docs_json,
            "fld_created_job_id": req.fld_created_job_id,
            "created_job_code": job_code,
            "fld_created_at": req.fld_created_at,
            "fld_updated_at": req.fld_updated_at,
        }
