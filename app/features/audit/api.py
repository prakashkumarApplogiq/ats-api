from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.audit.schemas import AuditLogList
from app.features.audit.service import AuditService
from app.shared.db import get_db


router = APIRouter()


@router.get("", response_model=AuditLogList)
def list_audit_logs(
    entity: str | None = Query(default=None),
    actor_email: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = AuditService(db)
    items, total = svc.list(
        entity=entity,
        limit=limit,
        offset=offset,
        actor_email=actor_email,
        date_from=date_from,
        date_to=date_to,
    )
    return AuditLogList(items=items, total=total)
