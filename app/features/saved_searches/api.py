from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.auth.api import get_current_user
from app.features.saved_searches.models import SavedSearch
from app.features.search.schemas import SavedSearchCreate, SavedSearchOut
from app.features.users.models import UserAccount
from app.shared.db import get_db

router = APIRouter()


def _to_out(row: SavedSearch) -> SavedSearchOut:
    return SavedSearchOut(
        fld_id=str(row.fld_id),
        fld_name=row.fld_name,
        fld_query_json=dict(row.fld_query_json or {}),
        fld_last_used_at=row.fld_last_used_at.isoformat() if row.fld_last_used_at else None,
        fld_created_at=row.fld_created_at.isoformat(),
        fld_updated_at=row.fld_updated_at.isoformat(),
    )


@router.get("", response_model=list[SavedSearchOut])
def list_saved(
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
    _=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    rows = (
        db.query(SavedSearch)
        .filter(SavedSearch.fld_user_id == user.fld_id, SavedSearch.fld_is_deleted.is_(False))
        .order_by(SavedSearch.fld_updated_at.desc())
        .all()
    )
    return [_to_out(r) for r in rows]


@router.post("", response_model=SavedSearchOut, status_code=status.HTTP_201_CREATED)
def create_saved(
    body: SavedSearchCreate,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
    _=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    now = datetime.now(timezone.utc)
    row = SavedSearch(
        fld_id=uuid.uuid4(),
        fld_user_id=user.fld_id,
        fld_name=body.name.strip(),
        fld_query_json=body.query_json,
        fld_last_used_at=None,
        fld_is_deleted=False,
        fld_created_at=now,
        fld_updated_at=now,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_out(row)


@router.delete("/{saved_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved(
    saved_id: str,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
    _=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    try:
        sid = uuid.UUID(saved_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid id")
    row = (
        db.query(SavedSearch)
        .filter(SavedSearch.fld_id == sid, SavedSearch.fld_user_id == user.fld_id, SavedSearch.fld_is_deleted.is_(False))
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    row.fld_is_deleted = True
    row.fld_updated_at = datetime.now(timezone.utc)
    db.commit()
    return None


@router.post("/{saved_id}/touch", response_model=SavedSearchOut)
def touch_saved(
    saved_id: str,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
    _=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    try:
        sid = uuid.UUID(saved_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid id")
    row = (
        db.query(SavedSearch)
        .filter(SavedSearch.fld_id == sid, SavedSearch.fld_user_id == user.fld_id, SavedSearch.fld_is_deleted.is_(False))
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    row.fld_last_used_at = datetime.now(timezone.utc)
    row.fld_updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)
    return _to_out(row)
