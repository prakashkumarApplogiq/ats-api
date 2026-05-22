from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.jobs.schemas import JobCreate, JobOut
from app.features.jobs.service import JobService
from app.features.companies.schemas import (
    CompanyActivityCreate,
    CompanyActivityOut,
    CompanyAgreementCreate,
    CompanyAgreementOut,
    CompanyContactCreate,
    CompanyContactOut,
    CompanyCreate,
    CompanyDocumentCreate,
    CompanyDocumentOut,
    CompanyList,
    CompanyNoteCreate,
    CompanyNoteOut,
    CompanyOut,
    CompanyUpdate,
)
from app.features.companies.service import CompanyService
from app.shared.db import get_db


router = APIRouter()


@router.get("", response_model=CompanyList)
def list_companies(
    search: str | None = Query(default=None),
    city: str | None = Query(default=None),
    industry: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    sort_by: str | None = Query(default="fld_created_at"),
    sort_order: str | None = Query(default="desc"),
    limit: int = Query(default=10, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    items, total = svc.list(
        search=search,
        city=city,
        industry=industry,
        status=status_filter,
        sort_by=sort_by,
        sort_order=sort_order,
        limit=limit,
        offset=offset,
    )
    return CompanyList(data=items, total=total)


@router.post("", response_model=CompanyOut, status_code=status.HTTP_201_CREATED)
def create_company(
    body: CompanyCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = CompanyService(db)
    try:
        return svc.create(body)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/{company_id}", response_model=CompanyOut)
def get_company(
    company_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    company = svc.get(company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Not found")
    return company


@router.patch("/{company_id}", response_model=CompanyOut)
def update_company(
    company_id: str,
    body: CompanyUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = CompanyService(db)
    company = svc.get(company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Not found")
    try:
        return svc.update(company, body)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.delete("/{company_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company(
    company_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = CompanyService(db)
    company = svc.get(company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete(company)
    return None


@router.get("/{company_id}/contacts", response_model=list[CompanyContactOut])
def list_company_contacts(
    company_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    if not svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    return svc.list_contacts(company_id)


@router.post("/{company_id}/contacts", response_model=CompanyContactOut, status_code=status.HTTP_201_CREATED)
def add_company_contact(
    company_id: str,
    body: CompanyContactCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    if not svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    return svc.add_contact(company_id, body)


@router.patch("/{company_id}/contacts/{contact_id}", response_model=CompanyContactOut)
def update_company_contact(
    company_id: str,
    contact_id: str,
    body: CompanyContactCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    row = svc.get_contact(company_id, contact_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update_contact(row, body)


@router.delete("/{company_id}/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company_contact(
    company_id: str,
    contact_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    row = svc.get_contact(company_id, contact_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete_contact(row)
    return None


@router.get("/{company_id}/documents", response_model=list[CompanyDocumentOut])
def list_company_documents(
    company_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    if not svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    return svc.list_documents(company_id)


@router.post("/{company_id}/documents", response_model=CompanyDocumentOut, status_code=status.HTTP_201_CREATED)
def add_company_document(
    company_id: str,
    body: CompanyDocumentCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    if not svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    return svc.add_document(company_id, body)


@router.post("/{company_id}/documents/upload", response_model=CompanyDocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_company_document(
    company_id: str,
    file: UploadFile = File(...),
    fld_document_type: str | None = Form(default=None),
    fld_version: int | None = Form(default=1),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    if not svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    content = await file.read()
    return svc.add_document_upload(
        company_id,
        filename=file.filename or "document.bin",
        file_bytes=content,
        document_type=fld_document_type,
        version=fld_version,
    )


@router.patch("/{company_id}/documents/{document_id}", response_model=CompanyDocumentOut)
def update_company_document(
    company_id: str,
    document_id: str,
    body: CompanyDocumentCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    row = svc.get_document(company_id, document_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update_document(row, body)


@router.patch("/{company_id}/documents/{document_id}/upload", response_model=CompanyDocumentOut)
async def update_company_document_upload(
    company_id: str,
    document_id: str,
    file: UploadFile | None = File(default=None),
    fld_document_type: str | None = Form(default=None),
    fld_version: int | None = Form(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    row = svc.get_document(company_id, document_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    content = await file.read() if file else None
    return svc.update_document_upload(
        row,
        filename=file.filename if file else None,
        file_bytes=content,
        document_type=fld_document_type,
        version=fld_version,
    )


@router.delete("/{company_id}/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company_document(
    company_id: str,
    document_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    row = svc.get_document(company_id, document_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete_document(row)
    return None


@router.get("/{company_id}/agreements", response_model=list[CompanyAgreementOut])
def list_company_agreements(
    company_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    if not svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    return svc.list_agreements(company_id)


@router.post("/{company_id}/agreements", response_model=CompanyAgreementOut, status_code=status.HTTP_201_CREATED)
def add_company_agreement(
    company_id: str,
    body: CompanyAgreementCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    if not svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    return svc.add_agreement(company_id, body)


@router.patch("/{company_id}/agreements/{agreement_id}", response_model=CompanyAgreementOut)
def update_company_agreement(
    company_id: str,
    agreement_id: str,
    body: CompanyAgreementCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    row = svc.get_agreement(company_id, agreement_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update_agreement(row, body)


@router.delete("/{company_id}/agreements/{agreement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company_agreement(
    company_id: str,
    agreement_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    row = svc.get_agreement(company_id, agreement_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete_agreement(row)
    return None


@router.get("/{company_id}/notes", response_model=list[CompanyNoteOut])
def list_company_notes(
    company_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    if not svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    return svc.list_notes(company_id)


@router.post("/{company_id}/notes", response_model=CompanyNoteOut, status_code=status.HTTP_201_CREATED)
def add_company_note(
    company_id: str,
    body: CompanyNoteCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    if not svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    return svc.add_note(company_id, body)


@router.patch("/{company_id}/notes/{note_id}", response_model=CompanyNoteOut)
def update_company_note(
    company_id: str,
    note_id: str,
    body: CompanyNoteCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    row = svc.get_note(company_id, note_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update_note(row, body)


@router.delete("/{company_id}/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company_note(
    company_id: str,
    note_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    row = svc.get_note(company_id, note_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete_note(row)
    return None


@router.get("/{company_id}/activity", response_model=list[CompanyActivityOut])
def list_company_activity(
    company_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    if not svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    return svc.list_activity(company_id)


@router.post("/{company_id}/activity", response_model=CompanyActivityOut, status_code=status.HTTP_201_CREATED)
def add_company_activity(
    company_id: str,
    body: CompanyActivityCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    if not svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    return svc.add_activity(company_id, body)


@router.patch("/{company_id}/activity/{activity_id}", response_model=CompanyActivityOut)
def update_company_activity(
    company_id: str,
    activity_id: str,
    body: CompanyActivityCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    row = svc.get_activity(company_id, activity_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return svc.update_activity(row, body)


@router.delete("/{company_id}/activity/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company_activity(
    company_id: str,
    activity_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = CompanyService(db)
    row = svc.get_activity(company_id, activity_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    svc.delete_activity(row)
    return None


@router.get("/{company_id}/jobs", response_model=list[JobOut])
def list_company_jobs(
    company_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    company_svc = CompanyService(db)
    if not company_svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    job_svc = JobService(db)
    jobs, _ = job_svc.list(
        search=None,
        company_id=company_id,
        location=None,
        work_mode=None,
        employment_type=None,
        priority=None,
        status=None,
        sort_by="fld_created_at",
        sort_order="desc",
        limit=200,
        offset=0,
    )
    return jobs


@router.post("/{company_id}/jobs", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def add_company_job(
    company_id: str,
    body: JobCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    company_svc = CompanyService(db)
    if not company_svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    job_svc = JobService(db)
    payload = body.model_copy(update={"fld_company_id": company_id})
    return job_svc.create(payload, actor_id=_user.fld_id)


@router.patch("/{company_id}/jobs/{job_id}", response_model=JobOut)
def update_company_job(
    company_id: str,
    job_id: str,
    body: JobCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    company_svc = CompanyService(db)
    if not company_svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    job_svc = JobService(db)
    row = job_svc.get(job_id)
    if not row or str(row.fld_company_id or "") != company_id:
        raise HTTPException(status_code=404, detail="Not found")
    payload = body.model_copy(update={"fld_company_id": company_id})
    return job_svc.update(row, payload, actor_id=_user.fld_id)


@router.delete("/{company_id}/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company_job(
    company_id: str,
    job_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    company_svc = CompanyService(db)
    if not company_svc.get(company_id):
        raise HTTPException(status_code=404, detail="Not found")
    job_svc = JobService(db)
    row = job_svc.get(job_id)
    if not row or str(row.fld_company_id or "") != company_id:
        raise HTTPException(status_code=404, detail="Not found")
    job_svc.delete(row)
    return None

