from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.auth.api import get_current_user
from app.features.candidates.models import Candidate
from app.features.search.schemas import TalentPoolCreate, TalentPoolMembersAdd, TalentPoolOut
from app.features.talent_pools.models import TalentPool, TalentPoolMember
from app.features.users.models import UserAccount
from app.shared.db import get_db

router = APIRouter()


def _pool_out(db: Session, row: TalentPool) -> TalentPoolOut:
    cnt = db.query(TalentPoolMember).filter(TalentPoolMember.fld_pool_id == row.fld_id).count()
    return TalentPoolOut(
        fld_id=str(row.fld_id),
        fld_name=row.fld_name,
        fld_description=row.fld_description,
        fld_created_at=row.fld_created_at.isoformat(),
        fld_updated_at=row.fld_updated_at.isoformat(),
        member_count=int(cnt),
    )


@router.get("", response_model=list[TalentPoolOut])
def list_pools(
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
    _=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    rows = (
        db.query(TalentPool)
        .filter(TalentPool.fld_user_id == user.fld_id, TalentPool.fld_is_deleted.is_(False))
        .order_by(TalentPool.fld_updated_at.desc())
        .all()
    )
    return [_pool_out(db, r) for r in rows]


@router.post("", response_model=TalentPoolOut, status_code=status.HTTP_201_CREATED)
def create_pool(
    body: TalentPoolCreate,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
    _=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    now = datetime.now(timezone.utc)
    row = TalentPool(
        fld_id=uuid.uuid4(),
        fld_user_id=user.fld_id,
        fld_name=body.name.strip(),
        fld_description=(body.description or "").strip() or None,
        fld_is_deleted=False,
        fld_created_at=now,
        fld_updated_at=now,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _pool_out(db, row)


@router.post("/{pool_id}/members", response_model=dict)
def add_members(
    pool_id: str,
    body: TalentPoolMembersAdd,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
    _=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    try:
        pid = uuid.UUID(pool_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid pool id")
    pool = (
        db.query(TalentPool)
        .filter(TalentPool.fld_id == pid, TalentPool.fld_user_id == user.fld_id, TalentPool.fld_is_deleted.is_(False))
        .first()
    )
    if not pool:
        raise HTTPException(status_code=404, detail="Pool not found")
    now = datetime.now(timezone.utc)
    added = 0
    for cid_str in body.candidate_ids:
        try:
            cid = uuid.UUID(cid_str)
        except Exception:
            continue
        if not db.query(Candidate).filter(Candidate.fld_id == cid, Candidate.fld_is_deleted.is_(False)).first():
            continue
        exists = (
            db.query(TalentPoolMember)
            .filter(TalentPoolMember.fld_pool_id == pid, TalentPoolMember.fld_candidate_id == cid)
            .first()
        )
        if exists:
            continue
        db.add(
            TalentPoolMember(
                fld_id=uuid.uuid4(),
                fld_pool_id=pid,
                fld_candidate_id=cid,
                fld_added_by_user_id=user.fld_id,
                fld_created_at=now,
            )
        )
        added += 1
    pool.fld_updated_at = now
    db.commit()
    return {"added": added}


@router.delete("/{pool_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pool(
    pool_id: str,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
    _=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    try:
        pid = uuid.UUID(pool_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid pool id")
    pool = (
        db.query(TalentPool)
        .filter(TalentPool.fld_id == pid, TalentPool.fld_user_id == user.fld_id, TalentPool.fld_is_deleted.is_(False))
        .first()
    )
    if not pool:
        raise HTTPException(status_code=404, detail="Not found")
    pool.fld_is_deleted = True
    pool.fld_updated_at = datetime.now(timezone.utc)
    db.commit()
    return None
