from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, WebSocket, WebSocketDisconnect, status
from jose import JWTError, jwt
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import require_roles
from app.features.jobs.schemas import (
    BoardSnapshotResponse,
    InterviewLevelOut,
    InterviewLevelUpdate,
    JobCandidateListResponse,
    CandidateJobAssignRequest,
    CandidateSubmissionCreate,
    CandidateSubmissionList,
    CandidateSubmissionOut,
    CandidateSubmissionUpdate,
    JobActivityCreate,
    JobActivityList,
    JobActivityOut,
    JobActivityUpdate,
    JobCreate,
    JobDocumentCreate,
    JobDocumentList,
    JobDocumentOut,
    JobDocumentUpdate,
    JobList,
    JobListItem,
    JobNoteCreate,
    JobNoteList,
    JobNoteOut,
    JobNoteUpdate,
    JobOut,
    JobStageCreate,
    JobStageList,
    JobStageOut,
    JobStageUpdate,
    JobTagCreate,
    JobTagList,
    JobTagMappingCreate,
    JobTagMappingList,
    JobTagMappingOut,
    JobTagMappingUpdate,
    JobTagOut,
    JobTagUpdate,
    UserOptionList,
    JobUpdate,
)
from app.features.jobs.models import CandidateSubmission
from app.features.jobs.realtime import board_ws_hub
from app.features.jobs.service import JobService
from app.features.users.models import UserAccount
from app.shared.db import get_db

from pathlib import Path
import os
from datetime import datetime, timezone


router = APIRouter()


def _public_url(request: Request, path: str | None) -> str | None:
    if not path:
        return None
    if path.startswith("/"):
        return str(request.base_url).rstrip("/") + path
    return path


@router.get("", response_model=JobList)
def list_jobs(
    request: Request,
    search: str | None = Query(default=None),
    company_id: str | None = Query(default=None),
    location: str | None = Query(default=None),
    work_mode: str | None = Query(default=None),
    employment_type: str | None = Query(default=None, alias="type"),
    priority: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    assigned_recruiter_id: str | None = Query(default=None),
    scope: str | None = Query(default=None),
    sort_by: str | None = Query(default="fld_created_at"),
    sort_order: str | None = Query(default="desc"),
    limit: int = Query(default=10, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    role_name = _user.role.fld_role_name if _user.role else ""
    if role_name == "Recruiter":
        assigned_recruiter_id = str(_user.fld_id)

    my_team_manager_id: str | None = None
    my_team_recruiter_ids: list[str] | None = None
    if role_name == "Manager" and (scope or "").strip().lower() == "my_team":
        my_team_manager_id = str(_user.fld_id)
        my_team_recruiter_ids = [
            str(x[0])
            for x in db.query(UserAccount.fld_id)
            .filter(
                UserAccount.fld_manager_id == _user.fld_id,
                UserAccount.fld_is_deleted.is_(False),
            )
            .all()
        ]

    svc = JobService(db)
    items, total = svc.list(
        search=search,
        company_id=company_id,
        location=location,
        work_mode=work_mode,
        employment_type=employment_type,
        priority=priority,
        status=status_filter,
        assigned_recruiter_id=assigned_recruiter_id,
        my_team_manager_id=my_team_manager_id,
        my_team_recruiter_ids=my_team_recruiter_ids,
        sort_by=sort_by,
        sort_order=sort_order,
        limit=limit,
        offset=offset,
    )
    # Build user lookup for all recruiter and account manager IDs in one shot
    from app.features.users.models import UserAccount as _UA
    user_ids = (
        {str(item.fld_assigned_recruiter_id) for item in items if item.fld_assigned_recruiter_id}
        | {str(item.fld_account_manager_id) for item in items if item.fld_account_manager_id}
    )
    user_map: dict[str, dict] = {}
    if user_ids:
        user_rows = db.query(_UA).filter(_UA.fld_id.in_(list(user_ids))).all()
        for u in user_rows:
            user_map[str(u.fld_id)] = {
                "name": f"{u.fld_firstname or ''} {u.fld_lastname or ''}".strip(),
                "picture": u.fld_profile_picture,
            }

    job_ids = [item.fld_id for item in items]
    submission_counts: dict[str, int] = {}
    pipeline_counts: dict[str, int] = {}
    terminal_statuses = ("drop", "onboarded")
    if job_ids:
        count_rows = (
            db.query(CandidateSubmission.fld_job_id, func.count(CandidateSubmission.fld_id))
            .filter(
                CandidateSubmission.fld_is_deleted.is_(False),
                CandidateSubmission.fld_job_id.in_(job_ids),
            )
            .group_by(CandidateSubmission.fld_job_id)
            .all()
        )
        submission_counts = {str(job_id): count for job_id, count in count_rows}
        pipeline_rows = (
            db.query(CandidateSubmission.fld_job_id, func.count(CandidateSubmission.fld_id))
            .filter(
                CandidateSubmission.fld_is_deleted.is_(False),
                CandidateSubmission.fld_job_id.in_(job_ids),
                ~func.lower(func.coalesce(CandidateSubmission.fld_status, "")).in_(terminal_statuses),
            )
            .group_by(CandidateSubmission.fld_job_id)
            .all()
        )
        pipeline_counts = {str(job_id): count for job_id, count in pipeline_rows}

    mapped = []
    for item in items:
        company_display, industry_display = svc.job_display_meta(str(item.fld_company_id) if item.fld_company_id else None)
        recruiter_info = user_map.get(str(item.fld_assigned_recruiter_id)) if item.fld_assigned_recruiter_id else None
        manager_info = user_map.get(str(item.fld_account_manager_id)) if item.fld_account_manager_id else None
        mapped.append(
            {
                "fld_id": item.fld_id,
                "fld_company_id": item.fld_company_id,
                "fld_job_title": item.fld_job_title,
                "fld_job_code": item.fld_job_code,
                "fld_job_description": item.fld_job_description,
                "fld_required_skills": item.fld_required_skills,
                "fld_preferred_skills": item.fld_preferred_skills,
                "fld_experience_min": item.fld_experience_min,
                "fld_experience_max": item.fld_experience_max,
                "fld_ctc_min": item.fld_ctc_min,
                "fld_ctc_max": item.fld_ctc_max,
                "fld_location": item.fld_location,
                "fld_work_mode": item.fld_work_mode,
                "fld_employment_type": item.fld_employment_type,
                "fld_no_of_positions": item.fld_no_of_positions,
                "fld_open_positions": item.fld_open_positions,
                "fld_priority": item.fld_priority,
                "fld_status": item.fld_status,
                "fld_open_date": item.fld_open_date,
                "fld_close_date": item.fld_close_date,
                "fld_account_manager_id": item.fld_account_manager_id,
                "fld_assigned_recruiter_id": item.fld_assigned_recruiter_id,
                "fld_notes": item.fld_notes,
                "fld_interview_levels": item.fld_interview_levels,
                "fld_created_by": item.fld_created_by,
                "fld_created_at": item.fld_created_at,
                "fld_updated_at": item.fld_updated_at,
                "company_display_name": company_display,
                "industry_display_name": industry_display,
                "recruiter_display_name": recruiter_info["name"] if recruiter_info else None,
                "recruiter_profile_picture": _public_url(request, recruiter_info["picture"]) if recruiter_info else None,
                "account_manager_display_name": manager_info["name"] if manager_info else None,
                "sourced_profiles_count": submission_counts.get(str(item.fld_id), 0),
                "pipeline_candidate_count": pipeline_counts.get(str(item.fld_id), 0),
            }
        )
    return JobList(data=mapped, total=total)


@router.get("/user-options", response_model=UserOptionList)
def list_user_options(
    role: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    return UserOptionList(data=svc.list_user_options(role))


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(
    body: JobCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    return svc.create(body, actor_id=_user.fld_id)


@router.get("/{job_id}/candidates", response_model=JobCandidateListResponse)
def list_job_candidates(
    job_id: str,
    search: str | None = Query(default=None),
    status: str | None = Query(default=None),
    location: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    job = svc.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    role = _user.role.fld_role_name if _user.role else ""
    if role == "Recruiter" and str(job.fld_assigned_recruiter_id) != str(_user.fld_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    offset = (page - 1) * page_size
    items, total = svc.list_job_candidates(
        job_id,
        search=search,
        status=status,
        location=location,
        limit=page_size,
        offset=offset,
    )
    total_pages = max(1, (total + page_size - 1) // page_size)
    return JobCandidateListResponse(
        data=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.patch("/{job_id}", response_model=JobOut)
def update_job(
    job_id: str,
    body: JobUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    job = svc.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update(job, body, actor_id=_user.fld_id)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(
    job_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = JobService(db)
    job = svc.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete(job)
    return None


@router.get("/stages", response_model=JobStageList)
def list_job_stages(
    job_id: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    items, total = svc.list_stages(job_id=job_id, search=search, limit=limit, offset=offset)
    return JobStageList(data=items, total=total)


@router.post("/stages", response_model=JobStageOut, status_code=status.HTTP_201_CREATED)
def create_job_stage(
    body: JobStageCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    return svc.create_stage(body)


@router.patch("/stages/{stage_id}", response_model=JobStageOut)
def update_job_stage(
    stage_id: str,
    body: JobStageUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_stage(stage_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update_stage(row, body)


@router.delete("/stages/{stage_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job_stage(
    stage_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_stage(stage_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete_stage(row)
    return None


@router.get("/submissions", response_model=CandidateSubmissionList)
def list_candidate_submissions(
    job_id: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    items, total = svc.list_submissions(job_id=job_id, status=status_filter, search=search, limit=limit, offset=offset)
    return CandidateSubmissionList(data=items, total=total)


@router.get("/submissions/{submission_id}/levels", response_model=list[InterviewLevelOut])
def list_submission_interview_levels(
    submission_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_submission(submission_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.submission_interview_levels(submission_id)


@router.patch("/submissions/{submission_id}/levels/{level}", response_model=InterviewLevelOut)
def update_submission_interview_level(
    submission_id: str,
    level: str,
    body: InterviewLevelUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    try:
        levels = svc.update_submission_interview_level(
            submission_id,
            level,
            body.model_dump(exclude_unset=True),
            sync_interview=True,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    match = next((x for x in levels if (x.get("level") or "").lower() == level.lower()), None)
    if not match:
        raise HTTPException(status_code=404, detail="Level not found")
    if row := svc.get_submission(submission_id):
        if row.fld_job_id:
            board_ws_hub.broadcast_sync(
                str(row.fld_job_id),
                {"type": "levels_updated", "job_id": str(row.fld_job_id), "submission_id": submission_id},
            )
    return match


@router.get("/boards/snapshot", response_model=BoardSnapshotResponse)
def board_snapshot(
    job_id: str = Query(...),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    job = svc.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    snapshot_role = _user.role.fld_role_name if _user.role else ""
    if snapshot_role == "Recruiter" and str(job.fld_assigned_recruiter_id) != str(_user.fld_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return BoardSnapshotResponse(job_id=job.fld_id, stages=svc.board_snapshot(job_id))


@router.get("/boards/pipeline-aggregate")
def pipeline_aggregate(
    scope: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    """Return per-stage candidate counts for all jobs visible to the caller.

    For Recruiters the result is automatically scoped to their assigned jobs.
    For Managers use scope=my_team to limit to the manager's team jobs.
    """
    from sqlalchemy import func, or_
    from app.features.jobs.models import Job, CandidateSubmission
    from app.features.users.models import UserAccount

    role = _user.role.fld_role_name if _user.role else ""
    job_q = db.query(Job.fld_id).filter(Job.fld_is_deleted.is_(False))
    if role == "Recruiter":
        job_q = job_q.filter(Job.fld_assigned_recruiter_id == _user.fld_id)
    elif role == "Manager" and (scope or "").strip().lower() == "my_team":
        recruiter_ids = [
            x[0]
            for x in db.query(UserAccount.fld_id)
            .filter(
                UserAccount.fld_manager_id == _user.fld_id,
                UserAccount.fld_is_deleted.is_(False),
            )
            .all()
        ]
        parts = [Job.fld_account_manager_id == _user.fld_id]
        if recruiter_ids:
            parts.append(Job.fld_assigned_recruiter_id.in_(recruiter_ids))
        job_q = job_q.filter(or_(*parts))
    job_ids = [r[0] for r in job_q.all()]

    if not job_ids:
        return []

    rows = (
        db.query(CandidateSubmission.fld_status, func.count(CandidateSubmission.fld_id))
        .filter(
            CandidateSubmission.fld_job_id.in_(job_ids),
            CandidateSubmission.fld_is_deleted.is_(False),
        )
        .group_by(CandidateSubmission.fld_status)
        .all()
    )
    return [{"stage_name": r[0] or "Unknown", "count": r[1]} for r in rows]


@router.post("/submissions", response_model=CandidateSubmissionOut, status_code=status.HTTP_201_CREATED)
def create_candidate_submission(
    body: CandidateSubmissionCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    return svc.create_submission(body)


@router.post("/submissions/assign", response_model=CandidateSubmissionOut, status_code=status.HTTP_201_CREATED)
def assign_candidate_to_job(
    body: CandidateJobAssignRequest,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    return svc.assign_candidate_to_job(
        job_id=body.fld_job_id,
        candidate_id=body.fld_candidate_id,
        actor_id=_user.fld_id,
    )


@router.patch("/submissions/{submission_id}", response_model=CandidateSubmissionOut)
def update_candidate_submission(
    submission_id: str,
    body: CandidateSubmissionUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_submission(submission_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    prev_status = row.fld_status
    updated = svc.update_submission(row, body)
    if body.fld_status is not None and body.fld_status != prev_status:
        svc.record_stage_changed_activity(updated, prev_status, body.fld_status, _user.fld_id)
        svc._notify_candidate_progress(updated, body.fld_status, prev_status)
        if updated.fld_job_id:
            board_ws_hub.broadcast_sync(
                str(updated.fld_job_id),
                {
                    "type": "submission_moved",
                    "job_id": str(updated.fld_job_id),
                    "submission_id": str(updated.fld_id),
                    "from_stage": prev_status,
                    "to_stage": body.fld_status,
                },
            )
    return updated


@router.delete("/submissions/{submission_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate_submission(
    submission_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_submission(submission_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete_submission(row)
    return None


@router.get("/activity", response_model=JobActivityList)
def list_job_activity(
    job_id: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    items, total = svc.list_activity(job_id=job_id, search=search, limit=limit, offset=offset)
    return JobActivityList(data=items, total=total)




@router.get("/notes", response_model=JobNoteList)
def list_job_notes(
    job_id: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    items, total = svc.list_notes(job_id=job_id, search=search, limit=limit, offset=offset)
    return JobNoteList(data=items, total=total)


@router.post("/notes", response_model=JobNoteOut, status_code=status.HTTP_201_CREATED)
def create_job_note(
    body: JobNoteCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.create_note(body)
    if row.fld_job_id:
        board_ws_hub.broadcast_sync(
            str(row.fld_job_id),
            {"type": "note_created", "job_id": str(row.fld_job_id), "note_id": str(row.fld_id)},
        )
    return row


@router.patch("/notes/{note_id}", response_model=JobNoteOut)
def update_job_note(
    note_id: str,
    body: JobNoteUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_note(note_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update_note(row, body)


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job_note(
    note_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_note(note_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete_note(row)
    return None


@router.get("/documents", response_model=JobDocumentList)
def list_job_documents(
    job_id: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    items, total = svc.list_documents(job_id=job_id, search=search, limit=limit, offset=offset)
    return JobDocumentList(data=items, total=total)


@router.post("/documents", response_model=JobDocumentOut, status_code=status.HTTP_201_CREATED)
def create_job_document(
    body: JobDocumentCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    return svc.create_document(body)


@router.post("/documents/upload", response_model=JobDocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_job_document(
    file: UploadFile = File(...),
    fld_job_id: str = Form(...),
    fld_document_type: str | None = Form(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    # Store locally under /uploads (served by StaticFiles in local dev).
    content = await file.read()
    uploads_root = Path(os.getenv("ATS_STORAGE_PATH") or (Path.cwd() / "uploads"))
    docs_dir = uploads_root / "job-documents"
    docs_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    safe_name = (file.filename or "document.bin").replace("\\", "_").replace("/", "_")
    storage_path = docs_dir / f"{fld_job_id}_{ts}_{safe_name}"
    storage_path.write_bytes(content)
    public_url = f"/uploads/job-documents/{storage_path.name}"

    svc = JobService(db)
    return svc.create_document(
        JobDocumentCreate(
            fld_job_id=uuid.UUID(fld_job_id),
            fld_document_type=(fld_document_type or "").strip() or "Other",
            fld_file_url=public_url,
        )
    )


@router.patch("/documents/{document_id}", response_model=JobDocumentOut)
def update_job_document(
    document_id: str,
    body: JobDocumentUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_document(document_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update_document(row, body)


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job_document(
    document_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_document(document_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete_document(row)
    return None


@router.get("/tags", response_model=JobTagList)
def list_job_tags(
    search: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    items, total = svc.list_tags(search=search, limit=limit, offset=offset)
    return JobTagList(data=items, total=total)


@router.post("/tags", response_model=JobTagOut, status_code=status.HTTP_201_CREATED)
def create_job_tag(
    body: JobTagCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    return svc.create_tag(body)


@router.patch("/tags/{tag_id}", response_model=JobTagOut)
def update_job_tag(
    tag_id: str,
    body: JobTagUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_tag(tag_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update_tag(row, body)


@router.delete("/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job_tag(
    tag_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_tag(tag_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete_tag(row)
    return None


@router.get("/tag-mapping", response_model=JobTagMappingList)
def list_job_tag_mapping(
    job_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    items, total = svc.list_tag_mapping(job_id=job_id, limit=limit, offset=offset)
    return JobTagMappingList(data=items, total=total)


@router.post("/tag-mapping", response_model=JobTagMappingOut, status_code=status.HTTP_201_CREATED)
def create_job_tag_mapping(
    body: JobTagMappingCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    return svc.create_tag_mapping(body)


@router.patch("/tag-mapping/{mapping_id}", response_model=JobTagMappingOut)
def update_job_tag_mapping(
    mapping_id: str,
    body: JobTagMappingUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_tag_mapping(mapping_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update_tag_mapping(row, body)


@router.delete("/tag-mapping/{mapping_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job_tag_mapping(
    mapping_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = JobService(db)
    row = svc.get_tag_mapping(mapping_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete_tag_mapping(row)
    return None


@router.get("/{job_id}", response_model=JobListItem)
def get_job(
    job_id: str,
    request: Request,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    from app.features.users.models import UserAccount as _UA

    svc = JobService(db)
    item = svc.get(job_id)
    if not item:
        raise HTTPException(status_code=404, detail="Job not found")
    role_name = _user.role.fld_role_name if _user.role else ""
    if role_name == "Recruiter" and str(item.fld_assigned_recruiter_id) != str(_user.fld_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    user_ids = set()
    if item.fld_assigned_recruiter_id:
        user_ids.add(str(item.fld_assigned_recruiter_id))
    if item.fld_account_manager_id:
        user_ids.add(str(item.fld_account_manager_id))
    user_map: dict[str, dict] = {}
    if user_ids:
        for u in db.query(_UA).filter(_UA.fld_id.in_(list(user_ids))).all():
            user_map[str(u.fld_id)] = {
                "name": f"{u.fld_firstname or ''} {u.fld_lastname or ''}".strip(),
                "picture": u.fld_profile_picture,
            }

    terminal_statuses = ("drop", "onboarded")
    submission_count = (
        db.query(func.count(CandidateSubmission.fld_id))
        .filter(
            CandidateSubmission.fld_is_deleted.is_(False),
            CandidateSubmission.fld_job_id == item.fld_id,
        )
        .scalar()
        or 0
    )
    pipeline_count = (
        db.query(func.count(CandidateSubmission.fld_id))
        .filter(
            CandidateSubmission.fld_is_deleted.is_(False),
            CandidateSubmission.fld_job_id == item.fld_id,
            ~func.lower(func.coalesce(CandidateSubmission.fld_status, "")).in_(terminal_statuses),
        )
        .scalar()
        or 0
    )

    company_display, industry_display = svc.job_display_meta(str(item.fld_company_id) if item.fld_company_id else None)
    recruiter_info = user_map.get(str(item.fld_assigned_recruiter_id)) if item.fld_assigned_recruiter_id else None
    manager_info = user_map.get(str(item.fld_account_manager_id)) if item.fld_account_manager_id else None
    return {
        "fld_id": item.fld_id,
        "fld_company_id": item.fld_company_id,
        "fld_job_title": item.fld_job_title,
        "fld_job_code": item.fld_job_code,
        "fld_job_description": item.fld_job_description,
        "fld_required_skills": item.fld_required_skills,
        "fld_preferred_skills": item.fld_preferred_skills,
        "fld_experience_min": item.fld_experience_min,
        "fld_experience_max": item.fld_experience_max,
        "fld_ctc_min": item.fld_ctc_min,
        "fld_ctc_max": item.fld_ctc_max,
        "fld_location": item.fld_location,
        "fld_work_mode": item.fld_work_mode,
        "fld_employment_type": item.fld_employment_type,
        "fld_no_of_positions": item.fld_no_of_positions,
        "fld_open_positions": item.fld_open_positions,
        "fld_priority": item.fld_priority,
        "fld_status": item.fld_status,
        "fld_open_date": item.fld_open_date,
        "fld_close_date": item.fld_close_date,
        "fld_account_manager_id": item.fld_account_manager_id,
        "fld_assigned_recruiter_id": item.fld_assigned_recruiter_id,
        "fld_notes": item.fld_notes,
        "fld_interview_levels": item.fld_interview_levels,
        "fld_created_by": item.fld_created_by,
        "fld_created_at": item.fld_created_at,
        "fld_updated_at": item.fld_updated_at,
        "company_display_name": company_display,
        "industry_display_name": industry_display,
        "recruiter_display_name": recruiter_info["name"] if recruiter_info else None,
        "recruiter_profile_picture": _public_url(request, recruiter_info["picture"]) if recruiter_info else None,
        "account_manager_display_name": manager_info["name"] if manager_info else None,
        "sourced_profiles_count": submission_count,
        "pipeline_candidate_count": pipeline_count,
    }


def _user_from_token(db: Session, token: str) -> UserAccount:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        user_id = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    try:
        user_uuid = uuid.UUID(str(user_id))
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = (
        db.query(UserAccount)
        .filter(
            UserAccount.fld_id == user_uuid,
            UserAccount.fld_is_active.is_(True),
            UserAccount.fld_is_deleted.is_(False),
        )
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return user


@router.websocket("/boards/ws/{job_id}")
async def board_websocket(websocket: WebSocket, job_id: str):
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008)
        return
    db = next(get_db())
    try:
        user = _user_from_token(db, token)
        role_name = user.role.fld_role_name if user.role else ""
        if role_name not in {"Admin", "Recruiter", "Manager"}:
            await websocket.close(code=1008)
            return
        await board_ws_hub.connect(job_id, websocket)
        await websocket.send_json({"type": "connected", "job_id": job_id})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    except Exception:
        await websocket.close(code=1011)
    finally:
        await board_ws_hub.disconnect(job_id, websocket)
        db.close()

