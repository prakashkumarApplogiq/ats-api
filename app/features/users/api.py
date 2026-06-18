from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.security import require_admin, require_roles
from app.features.users.models import UserAccount, RoleAccess
from app.features.users.schemas import (
    MyTeamUserUpdate,
    PaginatedUserResponse,
    UserResponse,
    MyTeamPermissionsResponse,
    UpdatePermissionsBody,
    UpdateJobAccessBody,
    JobAccessItem,
)
from app.features.users.service import UserService, total_pages
from app.features.jobs.models import Job
from app.shared.db import get_db


router = APIRouter()

def _public_url(request: Request, path: str | None) -> str | None:
    if not path:
        return None
    if path.startswith("/"):
        return str(request.base_url).rstrip("/") + path
    return path


def _uploads_dir() -> Path:
    return Path(os.getcwd()) / "uploads"


def _ext_for_upload(upload: UploadFile) -> str:
    name = (upload.filename or "").lower()
    if name.endswith(".png"):
        return ".png"
    if name.endswith(".jpg") or name.endswith(".jpeg"):
        return ".jpg"
    if name.endswith(".webp"):
        return ".webp"
    content_type = (upload.content_type or "").lower()
    if content_type == "image/png":
        return ".png"
    if content_type in {"image/jpeg", "image/jpg"}:
        return ".jpg"
    if content_type == "image/webp":
        return ".webp"
    raise HTTPException(status_code=400, detail="Unsupported image type (use PNG/JPG/WebP)")


def _save_profile_picture(user_id: UUID, upload: UploadFile) -> str:
    ext = _ext_for_upload(upload)
    content = upload.file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty image file")
    if len(content) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image too large (max 2MB)")
    user_id_str = str(user_id)
    target_dir = _uploads_dir() / "profile" / user_id_str
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{secrets.token_hex(8)}{ext}"
    (target_dir / filename).write_bytes(content)
    return f"/uploads/profile/{user_id_str}/{filename}"


def _display_name(u: UserAccount | None) -> str | None:
    if not u:
        return None
    name = f"{u.fld_firstname or ''} {u.fld_lastname or ''}".strip()
    return name or u.fld_email


def _user_to_response(request: Request, u, db: Session | None = None) -> UserResponse:
    manager_name = None
    manager_id = getattr(u, "fld_manager_id", None)
    if manager_id and db is not None:
        manager_name = _display_name(
            db.query(UserAccount)
            .filter(UserAccount.fld_id == manager_id, UserAccount.fld_is_deleted.is_(False))
            .first()
        )
    return UserResponse(
        fld_id=u.fld_id,
        fld_employee_id=u.fld_employee_id,
        fld_email=u.fld_email,
        fld_firstname=u.fld_firstname,
        fld_lastname=u.fld_lastname,
        fld_role_id=u.fld_role_id,
        role_name=u.role.fld_role_name if u.role else "",
        fld_department_id=u.fld_department_id,
        department_name=u.department.fld_department_name if u.department else "",
        fld_mobile=u.fld_mobile,
        fld_city_id=u.fld_city_id,
        city_name=u.city.fld_city_name if u.city else "",
        fld_address=u.fld_address,
        fld_is_active=u.fld_is_active,
        fld_last_login_at=u.fld_last_login_at,
        fld_created_at=u.fld_created_at,
        fld_updated_at=u.fld_updated_at,
        fld_profile_picture=_public_url(request, u.fld_profile_picture),
        fld_manager_id=getattr(u, "fld_manager_id", None),
        manager_name=manager_name,
    )


class AssignManagerBody(BaseModel):
    manager_id: Optional[UUID] = None


@router.get("/", response_model=PaginatedUserResponse)
def list_users(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=1000),
    sort_by: str = Query("fld_created_at"),
    sort_order: str = Query("desc"),
    search: str | None = Query(default=None),
    role_id: UUID | None = Query(default=None),
    department_id: UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    sort_by = (sort_by or "fld_created_at").strip()
    sort_order = (sort_order or "desc").strip().lower()
    if sort_order not in {"asc", "desc"}:
        sort_order = "desc"

    svc = UserService(db)
    rows, total = svc.get_users(
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        role_id=role_id,
        department_id=department_id,
        is_active=is_active,
    )
    return PaginatedUserResponse(
        data=[_user_to_response(request, u, db) for u in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages(total, page_size),
    )


@router.get("/my-team", response_model=PaginatedUserResponse)
def list_my_team(
    request: Request,
    manager_id: UUID | None = Query(default=None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=1000),
    sort_by: str = Query("fld_created_at"),
    sort_order: str = Query("desc"),
    search: str | None = Query(default=None),
    role_id: UUID | None = Query(default=None),
    department_id: UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager")),
):
    role_name = _user.role.fld_role_name if _user.role else ""
    base_role_type = _user.role.fld_base_role_type if _user.role else ""
    is_admin = role_name == "Admin" or base_role_type == "Admin"
    effective_manager_id: UUID | None = manager_id if is_admin else _user.fld_id

    if is_admin and not effective_manager_id:
        raise HTTPException(status_code=400, detail="manager_id is required for Admin")

    sort_by = (sort_by or "fld_created_at").strip()
    sort_order = (sort_order or "desc").strip().lower()
    if sort_order not in {"asc", "desc"}:
        sort_order = "desc"

    svc = UserService(db)
    rows, total = svc.get_team_users(
        manager_id=effective_manager_id,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        role_id=role_id,
        department_id=department_id,
        is_active=is_active,
    )
    return PaginatedUserResponse(
        data=[_user_to_response(request, u, db) for u in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages(total, page_size),
    )


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    request: Request,
    fld_firstname: str = Form(...),
    fld_lastname: str = Form(...),
    fld_employee_id: str | None = Form(default=None),
    fld_email: str = Form(...),
    fld_password: str | None = Form(default=None),
    fld_role_id: UUID = Form(...),
    fld_department_id: UUID = Form(...),
    fld_mobile: str = Form(...),
    fld_city_id: UUID = Form(...),
    fld_address: str | None = Form(default=None),
    fld_is_active: bool = Form(default=True),
    profile_picture: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    svc = UserService(db)
    try:
        u = svc.create_user(
            {
                "fld_firstname": fld_firstname,
                "fld_lastname": fld_lastname,
                "fld_employee_id": fld_employee_id,
                "fld_email": fld_email,
                "fld_password": fld_password,
                "fld_role_id": fld_role_id,
                "fld_department_id": fld_department_id,
                "fld_mobile": fld_mobile,
                "fld_city_id": fld_city_id,
                "fld_address": fld_address,
                "fld_is_active": fld_is_active,
            },
            avatar_url=None,
        )
        if profile_picture is not None:
            u.fld_profile_picture = _save_profile_picture(u.fld_id, profile_picture)
            db.commit()
            db.refresh(u)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return _user_to_response(request, u, db)


@router.get("/team")
def get_team_members(
    manager_id: UUID = Query(...),
    request: Request = None,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager")),
):
    members = db.query(UserAccount).filter(
        UserAccount.fld_manager_id == manager_id,
        UserAccount.fld_is_deleted.is_(False),
    ).all()
    return [_user_to_response(request, m, db) for m in members]


@router.get("/{user_id}", response_model=UserResponse)
def get_user(request: Request, user_id: UUID, db: Session = Depends(get_db), _=Depends(require_admin())):
    svc = UserService(db)
    u = svc.get_user(user_id)
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    return _user_to_response(request, u, db)


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    request: Request,
    user_id: UUID,
    fld_firstname: str | None = Form(default=None),
    fld_lastname: str | None = Form(default=None),
    fld_employee_id: str | None = Form(default=None),
    fld_email: str | None = Form(default=None),
    fld_password: str | None = Form(default=None),
    fld_role_id: UUID | None = Form(default=None),
    fld_department_id: UUID | None = Form(default=None),
    fld_mobile: str | None = Form(default=None),
    fld_city_id: UUID | None = Form(default=None),
    fld_address: str | None = Form(default=None),
    fld_is_active: bool | None = Form(default=None),
    profile_picture: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    svc = UserService(db)
    u = svc.get_user(user_id)
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    patch = {
        "fld_firstname": fld_firstname,
        "fld_lastname": fld_lastname,
        "fld_employee_id": fld_employee_id,
        "fld_email": fld_email,
        "fld_password": fld_password,
        "fld_role_id": fld_role_id,
        "fld_department_id": fld_department_id,
        "fld_mobile": fld_mobile,
        "fld_city_id": fld_city_id,
        "fld_address": fld_address,
        "fld_is_active": fld_is_active,
    }
    avatar_url = _save_profile_picture(user_id, profile_picture) if profile_picture is not None else None
    try:
        u = svc.update_user(u, patch, avatar_url=avatar_url)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return _user_to_response(request, u, db)


@router.patch("/{user_id}/my-team", response_model=UserResponse)
def update_my_team_member(
    request: Request,
    user_id: UUID,
    body: MyTeamUserUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager")),
):
    role_name = _user.role.fld_role_name if _user.role else ""
    base_role_type = _user.role.fld_base_role_type if _user.role else ""
    is_admin = role_name == "Admin" or base_role_type == "Admin"
    svc = UserService(db)
    u = svc.get_user(user_id)
    if not u:
        raise HTTPException(status_code=404, detail="User not found")

    if not is_admin:
        if not u.fld_manager_id or u.fld_manager_id != _user.fld_id:
            raise HTTPException(status_code=403, detail="Forbidden")

    patch = body.model_dump()
    try:
        u = svc.update_user(u, patch, avatar_url=None)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return _user_to_response(request, u, db)


@router.patch("/{user_id}/password")
def admin_set_password(
    user_id: UUID,
    fld_password: str = Form(...),
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    svc = UserService(db)
    u = svc.get_user(user_id)
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    try:
        svc.set_password(u, fld_password)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return {"ok": True}


@router.delete("/{user_id}")
def delete_user(user_id: UUID, db: Session = Depends(get_db), _=Depends(require_admin())):
    svc = UserService(db)
    u = svc.get_user(user_id)
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    svc.soft_delete_user(u)
    return {"ok": True}


@router.patch("/{user_id}/status", response_model=UserResponse)
def toggle_status(request: Request, user_id: UUID, db: Session = Depends(get_db), _=Depends(require_admin())):
    svc = UserService(db)
    u = svc.get_user(user_id)
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    u = svc.toggle_status(u)
    return _user_to_response(request, u, db)


@router.patch("/{user_id}/assign-manager", response_model=UserResponse)
def assign_manager(
    request: Request,
    user_id: UUID,
    body: AssignManagerBody,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin()),
):
    u = db.query(UserAccount).filter(UserAccount.fld_id == user_id, UserAccount.fld_is_deleted.is_(False)).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    if body.manager_id:
        mgr = db.query(UserAccount).filter(UserAccount.fld_id == body.manager_id, UserAccount.fld_is_deleted.is_(False)).first()
        if not mgr:
            raise HTTPException(status_code=404, detail="Manager not found")
            
    old_manager_id = u.fld_manager_id
    u.fld_manager_id = body.manager_id
    db.flush()
    
    # Audit log
    try:
        from app.features.audit.service import AuditService
        AuditService(db).write(
            actor_email=current_user.fld_email,
            action="ASSIGN_MANAGER",
            entity="user",
            entity_id=str(u.fld_id),
            before={"fld_manager_id": str(old_manager_id) if old_manager_id else None},
            after={"fld_manager_id": str(body.manager_id) if body.manager_id else None},
        )
    except Exception:
        pass

    if body.manager_id:
        try:
            from app.features.notifications.service import NotificationService

            mgr = db.query(UserAccount).filter(UserAccount.fld_id == body.manager_id).first()
            mgr_name = (
                f"{mgr.fld_firstname or ''} {mgr.fld_lastname or ''}".strip() if mgr else "Manager"
            )
            role_label = (u.role.fld_role_name if u.role else "Recruiter").strip()
            NotificationService(db).emit(
                user_id=u.fld_id,
                notif_type="team_assigned",
                title=f"Assigned to team: {mgr_name}",
                message=f"You were added to {mgr_name}'s team as {role_label}"[:200],
                entity="user",
                entity_id=str(u.fld_id),
                link="/my-team",
            )
        except Exception:
            pass
    db.commit()
    db.refresh(u)
    return _user_to_response(request, u, db)


@router.get("/my-team/{user_id}/permissions", response_model=MyTeamPermissionsResponse)
def get_my_team_permissions(
    user_id: UUID,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager")),
):
    u = db.query(UserAccount).filter(UserAccount.fld_id == user_id, UserAccount.fld_is_deleted.is_(False)).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")

    role_name = _user.role.fld_role_name if _user.role else ""
    base_role_type = _user.role.fld_base_role_type if _user.role else ""
    is_admin = role_name == "Admin" or base_role_type == "Admin"
    if not is_admin:
        if not u.fld_manager_id or u.fld_manager_id != _user.fld_id:
            raise HTTPException(status_code=403, detail="Forbidden")

    role = u.role
    res_perms = {}
    role_perms = role.fld_permissions if role else {}
    resources_matrix = role_perms.get("resources", {})
    
    features = ["candidates", "jobs", "tasks", "interviews"]
    for feat in features:
        val = "none"
        if role:
            if role.fld_role_name == "Admin" or role.fld_base_role_type == "Admin":
                val = "admin"
            else:
                feat_matrix = resources_matrix.get(feat, {})
                if feat_matrix.get("admin"):
                    val = "admin"
                elif feat_matrix.get("write") or feat_matrix.get("create"):
                    val = "write"
                elif feat_matrix.get("read"):
                    val = "read"
        
        overrides = u.fld_permission_overrides or {}
        if feat in overrides:
            val = overrides[feat]
        res_perms[feat] = val

    jobs = db.query(Job).filter(Job.fld_is_deleted.is_(False)).all()
    job_access = []
    job_overrides = u.fld_job_access_overrides or {}
    for job in jobs:
        job_id_str = str(job.fld_id)
        can_access = job_overrides.get(job_id_str, True)
        job_access.append(
            JobAccessItem(
                job_id=job_id_str,
                job_title=job.fld_job_title or job.fld_job_code or "Untitled job",
                can_access=can_access,
            )
        )

    return MyTeamPermissionsResponse(
        user_id=u.fld_id,
        role_id=u.fld_role_id,
        role_name=role.fld_role_name if role else "",
        permissions=res_perms,
        job_access=job_access,
    )


@router.patch("/my-team/{user_id}/permissions", response_model=MyTeamPermissionsResponse)
def update_my_team_permissions(
    user_id: UUID,
    body: UpdatePermissionsBody,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager")),
):
    u = db.query(UserAccount).filter(UserAccount.fld_id == user_id, UserAccount.fld_is_deleted.is_(False)).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")

    role_name = _user.role.fld_role_name if _user.role else ""
    base_role_type = _user.role.fld_base_role_type if _user.role else ""
    is_admin = role_name == "Admin" or base_role_type == "Admin"
    if not is_admin:
        if not u.fld_manager_id or u.fld_manager_id != _user.fld_id:
            raise HTTPException(status_code=403, detail="Forbidden")

    u.fld_permission_overrides = body.permissions
    db.commit()
    db.refresh(u)

    return get_my_team_permissions(user_id=user_id, db=db, _user=_user)


@router.patch("/my-team/{user_id}/job-access", response_model=MyTeamPermissionsResponse)
def update_my_team_job_access(
    user_id: UUID,
    body: UpdateJobAccessBody,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Manager")),
):
    u = db.query(UserAccount).filter(UserAccount.fld_id == user_id, UserAccount.fld_is_deleted.is_(False)).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")

    role_name = _user.role.fld_role_name if _user.role else ""
    base_role_type = _user.role.fld_base_role_type if _user.role else ""
    is_admin = role_name == "Admin" or base_role_type == "Admin"
    if not is_admin:
        if not u.fld_manager_id or u.fld_manager_id != _user.fld_id:
            raise HTTPException(status_code=403, detail="Forbidden")

    current_job_overrides = dict(u.fld_job_access_overrides or {})
    for item in body.job_access:
        current_job_overrides[item.job_id] = item.can_access
    u.fld_job_access_overrides = current_job_overrides
    db.commit()
    db.refresh(u)

    return get_my_team_permissions(user_id=user_id, db=db, _user=_user)

