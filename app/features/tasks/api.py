from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.tasks.schemas import (
    TaskApproveReject,
    TaskCreate,
    TaskList,
    TaskOut,
    TaskUpdate,
)
from app.features.tasks.service import TaskService
from app.shared.db import get_db

router = APIRouter()


def _public_url(request: Request, path: str | None) -> str | None:
    if not path:
        return None
    if path.startswith("/"):
        return str(request.base_url).rstrip("/") + path
    return path


def _enrich(task, db: Session, request: Request | None = None) -> dict:
    from app.features.users.models import UserAccount
    from app.features.jobs.models import Job

    out = {
        "fld_id": task.fld_id,
        "fld_title": task.fld_title,
        "fld_description": task.fld_description,
        "fld_task_type": task.fld_task_type,
        "fld_assigned_to": task.fld_assigned_to,
        "fld_related_job_id": task.fld_related_job_id,
        "fld_related_candidate_id": task.fld_related_candidate_id,
        "fld_due_date": task.fld_due_date,
        "fld_priority": task.fld_priority,
        "fld_status": task.fld_status,
        "fld_approval_required": task.fld_approval_required,
        "fld_approved_by": task.fld_approved_by,
        "fld_approval_notes": task.fld_approval_notes,
        "fld_created_by": task.fld_created_by,
        "fld_created_at": task.fld_created_at,
        "fld_updated_at": task.fld_updated_at,
        "assigned_to_name": None,
        "assigned_to_profile_picture": None,
        "related_job_title": None,
    }
    if task.fld_assigned_to:
        user = db.query(UserAccount).filter(UserAccount.fld_id == task.fld_assigned_to).first()
        if user:
            out["assigned_to_name"] = f"{user.fld_firstname or ''} {user.fld_lastname or ''}".strip()
            pic = user.fld_profile_picture
            out["assigned_to_profile_picture"] = _public_url(request, pic) if request else pic
    if task.fld_related_job_id:
        job = db.query(Job).filter(Job.fld_id == task.fld_related_job_id).first()
        if job:
            out["related_job_title"] = job.fld_job_title
    return out


@router.get("", response_model=TaskList)
def list_tasks(
    request: Request,
    assigned_to: str | None = Query(default=None),
    status: str | None = Query(default=None),
    created_by: str | None = Query(default=None),
    scope: str | None = Query(default=None),
    sort_by: str | None = Query(default="fld_created_at"),
    sort_order: str | None = Query(default="desc"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = TaskService(db)
    role = _user.role.fld_role_name if _user.role else ""
    assigned_to_ids: list[str] | None = None
    if role == "Recruiter":
        assigned_to = str(_user.fld_id)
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
        if assigned_to:
            assigned_to_ids = [assigned_to] if assigned_to in allowed else []
            assigned_to = None
        else:
            assigned_to_ids = sorted(allowed)
    # list() now returns pre-enriched dicts — no N+1 queries
    items, total = svc.list(
        assigned_to=assigned_to,
        status=status,
        created_by=created_by,
        assigned_to_ids=assigned_to_ids,
        sort_by=sort_by,
        sort_order=sort_order,
        limit=limit,
        offset=offset,
    )
    for row in items:
        row["assigned_to_profile_picture"] = _public_url(
            request, row.get("assigned_to_profile_picture")
        )
    return TaskList(data=items, total=total)


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    request: Request,
    body: TaskCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = TaskService(db)
    task = svc.create(body)
    return _enrich(task, db, request)


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    request: Request,
    task_id: str,
    body: TaskUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = TaskService(db)
    task = svc.update(task_id, body)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return _enrich(task, db, request)


@router.patch("/{task_id}/approve", response_model=TaskOut)
def approve_task(
    request: Request,
    task_id: str,
    body: TaskApproveReject,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager")),
):
    svc = TaskService(db)
    role = _user.role.fld_role_name if _user.role else ""
    try:
        task = svc.approve(
            task_id,
            approver_id=_user.fld_id,
            approver_role=role,
            approval_notes=body.fld_approval_notes,
        )
    except PermissionError:
        raise HTTPException(status_code=403, detail="You can only approve tasks in your team") from None
    except ValueError:
        raise HTTPException(status_code=400, detail="This task does not require approval") from None
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return _enrich(task, db, request)


@router.patch("/{task_id}/reject", response_model=TaskOut)
def reject_task(
    request: Request,
    task_id: str,
    body: TaskApproveReject,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager")),
):
    svc = TaskService(db)
    role = _user.role.fld_role_name if _user.role else ""
    try:
        task = svc.reject(
            task_id,
            approver_id=_user.fld_id,
            approver_role=role,
            approval_notes=body.fld_approval_notes,
        )
    except PermissionError:
        raise HTTPException(status_code=403, detail="You can only reject tasks in your team") from None
    except ValueError:
        raise HTTPException(status_code=400, detail="This task does not require approval") from None
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return _enrich(task, db, request)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = TaskService(db)
    if not svc.delete(task_id):
        raise HTTPException(status_code=404, detail="Task not found")
