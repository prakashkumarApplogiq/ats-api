from __future__ import annotations

from datetime import date
from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.users.models import UserAccount
from app.features.candidates.schemas import (
    CandidateCreate,
    CandidateDocumentOut,
    CandidateOut,
    CandidateListResponse,
    CandidateUpdate,
)
from app.features.candidates.service import CandidateService
from app.features.jobs.schemas import (
    CandidateAssignedJobListResponse,
    CandidateAssignedJobsCountResponse,
)
from app.features.jobs.service import JobService
from app.features.search.schemas import CandidateSearchRequest, CandidateSearchResponse
from app.features.search.service import search_candidates
from app.shared.db import get_db


router = APIRouter()


def _total_pages(total: int, page_size: int) -> int:
    if page_size <= 0:
        return 1
    return max(1, (total + page_size - 1) // page_size)


def _public_url(request: Request, path: str | None) -> str | None:
    if not path:
        return None
    if path.startswith("/"):
        return str(request.base_url).rstrip("/") + path
    return path


def _image_ext(upload: UploadFile) -> str:
    name = (upload.filename or "").lower()
    if name.endswith(".png"):
        return ".png"
    if name.endswith(".jpg") or name.endswith(".jpeg"):
        return ".jpg"
    if name.endswith(".webp"):
        return ".webp"
    ct = (upload.content_type or "").lower()
    if ct == "image/png":
        return ".png"
    if ct in ("image/jpeg", "image/jpg"):
        return ".jpg"
    if ct == "image/webp":
        return ".webp"
    raise HTTPException(status_code=400, detail="Unsupported image type (use PNG/JPG/WebP)")


@router.get("", response_model=CandidateListResponse)
def list_candidates(
    request: Request,
    # New (User module style)
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=500),
    search: str | None = Query(default=None),
    location: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    expected_ctc_min: float | None = Query(default=None, ge=0),
    expected_ctc_max: float | None = Query(default=None, ge=0),
    created_from: date | None = Query(default=None),
    created_to: date | None = Query(default=None),
    experience_min: float | None = Query(default=None, ge=0, le=80),
    experience_max: float | None = Query(default=None, ge=0, le=80),
    notice_period_max: int | None = Query(default=None, ge=0, le=3650),
    current_company: str | None = Query(default=None),
    skills_all: list[str] | None = Query(default=None),
    skills_or: list[str] | None = Query(default=None),
    sort_by: str = Query(default="fld_created_at"),
    sort_order: str = Query(default="desc"),
    # Legacy (kept for backward compatibility with early UI)
    q: str | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int | None = Query(default=None, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CandidateService(db)

    # If legacy params are used, convert them to page/page_size
    eff_search = (search or q) or None
    if limit is not None:
        page_size = limit
    if offset is not None and page_size:
        page = (offset // page_size) + 1

    items, total = svc.list(
        search=eff_search,
        location=location,
        status=status_filter,
        expected_ctc_min=expected_ctc_min,
        expected_ctc_max=expected_ctc_max,
        created_from=created_from,
        created_to=created_to,
        experience_min=experience_min,
        experience_max=experience_max,
        notice_period_max=notice_period_max,
        current_company=current_company,
        skills_all=[s for s in (skills_all or []) if s and str(s).strip()] or None,
        skills_or=[s for s in (skills_or or []) if s and str(s).strip()] or None,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    for item in items:
        item.fld_profile_image = _public_url(request, item.fld_profile_image)
    return CandidateListResponse(
        data=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=_total_pages(total, page_size),
    )


@router.post("/search", response_model=CandidateSearchResponse)
def candidate_search(
    body: CandidateSearchRequest,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    return search_candidates(db, body)


@router.get("/duplicates", response_model=list[CandidateOut])
def list_duplicates(
    email: str | None = Query(default=None),
    phone: str | None = Query(default=None),
    exclude_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CandidateService(db)
    rows = svc.find_duplicate_candidates(email, phone, exclude_candidate_id=exclude_id)
    return [CandidateOut.model_validate(x) for x in rows]


@router.post("", response_model=CandidateOut, status_code=status.HTTP_201_CREATED)
def create_candidate(
    body: CandidateCreate,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CandidateService(db)
    return svc.create(body, created_by=str(user.fld_id))


@router.get("/assigned-jobs/counts", response_model=CandidateAssignedJobsCountResponse)
def assigned_jobs_counts(
    candidate_ids: list[str] = Query(default=[]),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    role = _user.role.fld_role_name if _user.role else ""
    recruiter_id = str(_user.fld_id) if role == "Recruiter" else None
    counts = JobService(db).count_assigned_jobs_by_candidates(
        candidate_ids,
        recruiter_id=recruiter_id,
    )
    return CandidateAssignedJobsCountResponse(counts=counts)


@router.get("/{candidate_id}", response_model=CandidateOut)
def get_candidate(
    candidate_id: str,
    request: Request,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CandidateService(db)
    cand = svc.get(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Not found")
    cand.fld_profile_image = _public_url(request, cand.fld_profile_image)
    return cand


@router.get("/{candidate_id}/assigned-jobs", response_model=CandidateAssignedJobListResponse)
def list_candidate_assigned_jobs(
    candidate_id: str,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    cand_svc = CandidateService(db)
    cand = cand_svc.get(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate not found")
    role = _user.role.fld_role_name if _user.role else ""
    recruiter_id = str(_user.fld_id) if role == "Recruiter" else None
    job_svc = JobService(db)
    items, total = job_svc.list_candidate_assigned_jobs(
        candidate_id,
        recruiter_id=recruiter_id,
        limit=limit,
        offset=offset,
    )
    return CandidateAssignedJobListResponse(data=items, total=total)


@router.patch("/{candidate_id}", response_model=CandidateOut)
def update_candidate(
    candidate_id: str,
    body: CandidateUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CandidateService(db)
    cand = svc.get(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update(cand, body)


@router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate(
    candidate_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = CandidateService(db)
    cand = svc.get(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete(cand)
    return None


@router.post(
    "/{candidate_id}/resumes",
    response_model=CandidateDocumentOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_resume(
    candidate_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CandidateService(db)
    cand = svc.get(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Not found")

    content = await file.read()
    resume = svc.save_resume_and_parse(
        candidate_id=cand.fld_id,
        filename=file.filename or "resume",
        content_type=file.content_type or "",
        file_bytes=content,
    )
    return resume


@router.get("/{candidate_id}/resumes", response_model=list[CandidateDocumentOut])
def list_resumes(
    candidate_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CandidateService(db)
    cand = svc.get(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.list_resumes(cand.fld_id)


@router.get("/{candidate_id}/resumes/{document_id}/download")
def download_resume(
    candidate_id: str,
    document_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CandidateService(db)
    cand = svc.get(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Not found")
    doc = svc.get_resume(cand.fld_id, document_id)
    if not doc or not doc.fld_file_url:
        raise HTTPException(status_code=404, detail="Resume not found")
    file_path = Path(doc.fld_file_url)
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Resume file missing")
    return FileResponse(path=file_path, filename=file_path.name, media_type="application/octet-stream")


@router.post("/{candidate_id}/resumes/{document_id}/download-token")
def create_resume_download_token(
    candidate_id: str,
    document_id: str,
    request: Request,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CandidateService(db)
    cand = svc.get(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Not found")
    doc = svc.get_resume(cand.fld_id, document_id)
    if not doc or not doc.fld_file_url:
        raise HTTPException(status_code=404, detail="Resume not found")
    token = svc.create_resume_download_token(cand.fld_id, doc.fld_id)
    base = str(request.base_url).rstrip("/")
    return {
        "token": token,
        "download_url": f"{base}/api/v1/candidates/resumes/download?{urlencode({'token': token})}",
    }


@router.get("/resumes/download")
def download_resume_by_token(
    token: str = Query(..., min_length=20),
    db: Session = Depends(get_db),
):
    svc = CandidateService(db)
    try:
        candidate_id, document_id = svc.parse_resume_download_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    doc = svc.get_resume(candidate_id, document_id)
    if not doc or not doc.fld_file_url:
        raise HTTPException(status_code=404, detail="Resume not found")
    file_path = Path(doc.fld_file_url)
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Resume file missing")
    return FileResponse(path=file_path, filename=file_path.name, media_type="application/octet-stream")


@router.post("/resumes/parse")
async def parse_resume_only(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CandidateService(db)
    content = await file.read()
    fields = svc.parse_resume_bytes(file.filename or "resume", content)
    return JSONResponse({"extracted_fields": fields})


@router.post("/{candidate_id}/photo", response_model=CandidateOut)
async def upload_candidate_photo(
    candidate_id: str,
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    ext = _image_ext(file)
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image too large (max 2MB)")

    svc = CandidateService(db)
    cand = svc.get(candidate_id)
    if not cand:
        raise HTTPException(status_code=404, detail="Not found")
    updated = svc.save_profile_image(cand, file.filename or "photo", content, ext)
    updated.fld_profile_image = _public_url(request, updated.fld_profile_image)
    return updated

