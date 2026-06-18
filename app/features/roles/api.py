from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.features.roles.schemas import (
    PaginatedRoleResponse,
    RoleCreate,
    RoleResponse,
    RoleUpdate,
)
from app.features.roles.service import RoleService, total_pages
from app.shared.db import get_db


router = APIRouter()


@router.get("/", response_model=PaginatedRoleResponse)
def list_roles(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=1000),
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    svc = RoleService(db)
    rows, total = svc.get_roles(page=page, page_size=page_size)
    data = [
        RoleResponse(
            fld_role_id=r.fld_role_id,
            fld_role_name=r.fld_role_name,
            fld_description=r.fld_description,
            fld_base_role_type=r.fld_base_role_type,
            fld_permissions=r.fld_permissions,
            fld_is_active=r.fld_is_active,
            user_count=user_count,
            fld_created_at=r.fld_created_at,
        )
        for (r, user_count) in rows
    ]
    return PaginatedRoleResponse(
        data=data,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages(total, page_size),
    )


@router.post("/", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
def create_role(
    body: RoleCreate,
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    svc = RoleService(db)
    try:
        role = svc.create_role(body.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return RoleResponse(
        fld_role_id=role.fld_role_id,
        fld_role_name=role.fld_role_name,
        fld_description=role.fld_description,
        fld_base_role_type=role.fld_base_role_type,
        fld_permissions=role.fld_permissions,
        fld_is_active=role.fld_is_active,
        user_count=0,
        fld_created_at=role.fld_created_at,
    )


@router.get("/{role_id}", response_model=RoleResponse)
def get_role(role_id: UUID, db: Session = Depends(get_db), _=Depends(require_admin())):
    svc = RoleService(db)
    role = svc.get_role(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    from app.features.users.models import UserAccount

    count = (
        db.query(UserAccount)
        .filter(UserAccount.fld_role_id == role.fld_role_id, UserAccount.fld_is_deleted.is_(False))
        .count()
    )
    return RoleResponse(
        fld_role_id=role.fld_role_id,
        fld_role_name=role.fld_role_name,
        fld_description=role.fld_description,
        fld_base_role_type=role.fld_base_role_type,
        fld_permissions=role.fld_permissions,
        fld_is_active=role.fld_is_active,
        user_count=count,
        fld_created_at=role.fld_created_at,
    )


@router.put("/{role_id}", response_model=RoleResponse)
def update_role(
    role_id: UUID,
    body: RoleUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    svc = RoleService(db)
    role = svc.get_role(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    try:
        role = svc.update_role(role, body.model_dump(exclude_unset=True))
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    from app.features.users.models import UserAccount

    count = (
        db.query(UserAccount)
        .filter(UserAccount.fld_role_id == role.fld_role_id, UserAccount.fld_is_deleted.is_(False))
        .count()
    )
    return RoleResponse(
        fld_role_id=role.fld_role_id,
        fld_role_name=role.fld_role_name,
        fld_description=role.fld_description,
        fld_base_role_type=role.fld_base_role_type,
        fld_permissions=role.fld_permissions,
        fld_is_active=role.fld_is_active,
        user_count=count,
        fld_created_at=role.fld_created_at,
    )


@router.delete("/{role_id}")
def delete_role(role_id: UUID, db: Session = Depends(get_db), _=Depends(require_admin())):
    svc = RoleService(db)
    role = svc.get_role(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    try:
        svc.delete_role(role)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        count = int(str(e))
        raise HTTPException(status_code=409, detail=f"Role assigned to {count} users")
    return {"ok": True}
