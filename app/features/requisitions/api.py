from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.audit.service import AuditService
from app.features.requisitions.schemas import (
    ApproveBody,
    RequisitionCreate,
    RequisitionList,
    RequisitionOut,
    RequisitionUpdate,
)
from app.features.requisitions.service import RequisitionService, RequisitionSubmitError
from app.shared.db import get_db

router = APIRouter()


@router.get("", response_model=RequisitionList)
def list_requisitions(
    search: str | None = Query(default=None),
    location: str | None = Query(default=None),
    employment_type: str | None = Query(default=None),
    work_mode: str | None = Query(default=None),
    company_id: str | None = Query(default=None),
    industry: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    status: str | None = Query(default=None),
    raised_by: str | None = Query(default=None),
    scope: str | None = Query(default=None),
    sort_by: str = Query(default="fld_created_at"),
    sort_order: str = Query(default="desc"),
    limit: int = Query(default=20, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager", "Recruiter")),
):
    svc = RequisitionService(db)
    # Recruiters only see their own requisitions
    role = _user.role.fld_role_name if _user.role else ""
    if role == "Recruiter" and not raised_by:
        raised_by = str(_user.fld_id)
    raised_by_ids: list[str] | None = None
    if role == "Manager" and (scope or "").strip().lower() == "my_team":
        from app.features.users.models import UserAccount

        allowed = {str(_user.fld_id)}
        allowed |= {
            str(x[0])
            for x in db.query(UserAccount.fld_id)
            .filter(
                UserAccount.fld_manager_id == _user.fld_id,
                UserAccount.fld_is_deleted.is_(False),
            )
            .all()
        }
        if raised_by:
            raised_by_ids = [raised_by] if raised_by in allowed else []
            raised_by = None
        else:
            raised_by_ids = sorted(allowed)
    items, total = svc.list(
        search=search,
        location=location,
        employment_type=employment_type,
        work_mode=work_mode,
        company_id=company_id,
        industry=industry,
        priority=priority,
        status=status,
        raised_by=raised_by,
        raised_by_ids=raised_by_ids,
        sort_by=sort_by,
        sort_order=sort_order,
        limit=limit,
        offset=offset,
    )
    return RequisitionList(data=items, total=total)


@router.post("", response_model=RequisitionOut, status_code=201)
def create_requisition(
    body: RequisitionCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager", "Recruiter")),
):
    svc = RequisitionService(db)
    data = body.model_dump(exclude_unset=False)
    role = _user.role.fld_role_name if _user.role else ""
    initial_status = "Pending Approval" if role == "Recruiter" else "Draft"
    item = svc.create(data, raised_by_id=str(_user.fld_id), initial_status=initial_status)
    AuditService(db).write(
        actor_email=getattr(_user, "fld_email", ""),
        action="create",
        entity="requisition",
        entity_id=str(item["fld_id"]),
        before={},
        after=data,
    )
    return item


@router.get("/{req_id}", response_model=RequisitionOut)
def get_requisition(
    req_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager", "Recruiter")),
):
    req = RequisitionService(db).get(req_id)
    if not req:
        raise HTTPException(status_code=404, detail="Requisition not found")
    return RequisitionService(db)._enrich(req)


@router.patch("/{req_id}", response_model=RequisitionOut)
def update_requisition(
    req_id: str,
    body: RequisitionUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager", "Recruiter")),
):
    svc = RequisitionService(db)
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    item = svc.update(req_id, data)
    if not item:
        raise HTTPException(status_code=404, detail="Requisition not found")
    return item


@router.post("/{req_id}/submit", response_model=RequisitionOut)
def submit_requisition(
    req_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager", "Recruiter")),
):
    svc = RequisitionService(db)
    role = _user.role.fld_role_name if _user.role else ""
    try:
        return svc.submit(req_id, str(_user.fld_id), role)
    except RequisitionSubmitError as e:
        if e.code == "not_found":
            raise HTTPException(status_code=404, detail=e.message) from e
        if e.code == "forbidden":
            raise HTTPException(status_code=403, detail=e.message) from e
        raise HTTPException(status_code=400, detail=e.message) from e


@router.patch("/{req_id}/approve", response_model=RequisitionOut)
def approve_requisition(
    req_id: str,
    body: ApproveBody,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager")),
):
    from app.features.users.models import UserAccount

    svc = RequisitionService(db)
    role = _user.role.fld_role_name if _user.role else ""
    if role == "Manager":
        req = svc.get(req_id)
        if not req:
            raise HTTPException(status_code=404, detail="Requisition not found")
        if not req.fld_raised_by:
            raise HTTPException(
                status_code=400,
                detail="Requisition has no assigned recruiter; cannot create job",
            )
        allowed = {
            str(x[0])
            for x in db.query(UserAccount.fld_id)
            .filter(
                UserAccount.fld_manager_id == _user.fld_id,
                UserAccount.fld_is_deleted.is_(False),
            )
            .all()
        }
        if str(req.fld_raised_by) not in allowed:
            raise HTTPException(status_code=403, detail="Requisition is not in your team")
    item = svc.approve(req_id, str(_user.fld_id), body.notes)
    if not item:
        if not svc.get(req_id):
            raise HTTPException(status_code=404, detail="Requisition not found")
        raise HTTPException(
            status_code=400,
            detail="Requisition cannot be approved (must be Pending Approval without an existing job)",
        )
    return item


@router.patch("/{req_id}/reject", response_model=RequisitionOut)
def reject_requisition(
    req_id: str,
    body: ApproveBody,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager")),
):
    svc = RequisitionService(db)
    item = svc.reject(req_id, str(_user.fld_id), body.notes)
    if not item:
        if not svc.get(req_id):
            raise HTTPException(status_code=404, detail="Requisition not found")
        raise HTTPException(status_code=400, detail="Only Pending Approval requisitions can be rejected")
    return item


@router.delete("/{req_id}")
def delete_requisition(
    req_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager", "Recruiter")),
):
    ok = RequisitionService(db).delete(req_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Requisition not found")
    return {"ok": True}
