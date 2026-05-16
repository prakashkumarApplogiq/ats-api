from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.notifications.schemas import (
    MarkReadRequest,
    NotificationList,
    NotificationOut,
    UnreadCountOut,
)
from app.features.notifications.service import NotificationService
from app.shared.db import get_db

router = APIRouter()


@router.get("", response_model=NotificationList)
def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = NotificationService(db)
    items, total = svc.list(_user.fld_id, unread_only=unread_only, limit=limit, offset=offset)
    return NotificationList(
        data=[NotificationOut.model_validate(x) for x in items],
        total=total,
    )


@router.get("/unread-count", response_model=UnreadCountOut)
def unread_count(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    n = NotificationService(db).unread_count(_user.fld_id)
    return UnreadCountOut(unread=n)


@router.patch("/read", response_model=dict)
def mark_read(
    body: MarkReadRequest,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    n = NotificationService(db).mark_read(_user.fld_id, body.ids)
    return {"updated": n}


@router.patch("/read-all", response_model=dict)
def mark_all_read(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    n = NotificationService(db).mark_all_read(_user.fld_id)
    return {"updated": n}
