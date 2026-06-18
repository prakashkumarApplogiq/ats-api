from __future__ import annotations

import os
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi import UploadFile, File
from sqlalchemy.orm import Session

from app.features.auth.api import get_current_user
from app.features.auth.schemas import MeResponse
from app.features.auth.service import verify_password
from app.features.profile.schemas import (
    ChangePasswordRequest,
    ProfileUpdate,
    SessionInfo,
    UserPreferenceOut,
    UserPreferenceUpdate,
)
from app.features.users.models import PasswordHistory, UserAccount, UserLoginHistory, UserPreference
from app.shared.db import engine, get_db


router = APIRouter()

def _public_url(request: Request, path: str | None) -> str | None:
    if not path:
        return None
    # If stored as a relative StaticFiles path, expose as absolute URL so it works
    # when UI and API are on different origins.
    if path.startswith("/"):
        return str(request.base_url).rstrip("/") + path
    return path


def _uploads_dir() -> Path:
    # Keep in sync with app.main static mount (cwd/uploads)
    return Path(os.getcwd()) / "uploads"


def _ext_for_upload(upload: UploadFile) -> str:
    name = (upload.filename or "").lower()
    if name.endswith(".png"):
        return ".png"
    if name.endswith(".jpg") or name.endswith(".jpeg"):
        return ".jpg"
    if name.endswith(".webp"):
        return ".webp"
    # fallback: try content-type
    ct = (upload.content_type or "").lower()
    if ct == "image/png":
        return ".png"
    if ct in ("image/jpeg", "image/jpg"):
        return ".jpg"
    if ct == "image/webp":
        return ".webp"
    raise HTTPException(status_code=400, detail="Unsupported image type (use PNG/JPG/WebP)")


def _ensure_preferences_table() -> None:
    UserPreference.__table__.create(bind=engine, checkfirst=True)


def _get_or_create_preferences(db: Session, user_id) -> UserPreference:
    _ensure_preferences_table()
    row = db.query(UserPreference).filter(UserPreference.fld_userid == user_id).first()
    if row:
        return row
    row = UserPreference(fld_userid=user_id, fld_theme="system")
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/me", response_model=MeResponse)
def get_me(
    request: Request,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user),
):
    u = current_user
    return MeResponse(
        fld_id=u.fld_id,
        fld_employee_id=u.fld_employee_id,
        fld_email=u.fld_email,
        fld_firstname=u.fld_firstname,
        fld_lastname=u.fld_lastname,
        fld_mobile=u.fld_mobile,
        fld_address=u.fld_address,
        fld_profile_picture=_public_url(request, u.fld_profile_picture),
        fld_is_active=u.fld_is_active,
        fld_role_id=u.fld_role_id,
        role_name=u.role.fld_role_name if u.role else "",
        fld_base_role_type=u.role.fld_base_role_type if u.role else "Recruiter",
        fld_permissions=u.merged_permissions,
        fld_department_id=u.fld_department_id,
        department_name=u.department.fld_department_name if u.department else "",
        fld_city_id=u.fld_city_id,
        city_name=u.city.fld_city_name if u.city else "",
        fld_last_login_at=u.fld_last_login_at,
        fld_created_at=u.fld_created_at,
    )


@router.put("/me", response_model=MeResponse)
def update_me(
    body: ProfileUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user),
):
    u = current_user
    patch = body.model_dump(exclude_unset=True)

    # non-admin cannot change role or department
    role_name = u.role.fld_role_name if u.role else ""
    if role_name != "Admin":
        patch.pop("fld_role_id", None)
        patch.pop("fld_department_id", None)

    for k, v in patch.items():
        if v is None:
            continue
        setattr(u, k, v)
    db.commit()
    db.refresh(u)
    return get_me(request=request, db=db, current_user=u)


@router.post("/photo", response_model=MeResponse)
async def upload_profile_photo(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user),
):
    # Basic validation
    ext = _ext_for_upload(file)
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    # 2MB cap (simple guardrail)
    if len(content) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image too large (max 2MB)")

    user_id = str(current_user.fld_id)
    target_dir = _uploads_dir() / "profile" / user_id
    target_dir.mkdir(parents=True, exist_ok=True)

    fname = f"{secrets.token_hex(8)}{ext}"
    abs_path = target_dir / fname
    abs_path.write_bytes(content)

    # store as a URL path served by StaticFiles
    current_user.fld_profile_picture = f"/uploads/profile/{user_id}/{fname}"
    db.commit()
    db.refresh(current_user)
    return get_me(request=request, db=db, current_user=current_user)


@router.post("/change-password")
def change_password(
    body: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user),
):
    u = current_user
    if not verify_password(body.current_password, u.fld_password_hash):
        raise HTTPException(status_code=400, detail="Invalid current password")

    recent = (
        db.query(PasswordHistory)
        .filter(PasswordHistory.fld_userid == u.fld_id, PasswordHistory.fld_is_deleted.is_(False))
        .order_by(PasswordHistory.fld_changed_at.desc())
        .limit(5)
        .all()
    )
    if verify_password(body.new_password, u.fld_password_hash):
        raise HTTPException(status_code=400, detail="Password recently used")
    for h in recent:
        if verify_password(body.new_password, h.fld_old_password_hash):
            raise HTTPException(status_code=400, detail="Password recently used")

    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    db.add(
        PasswordHistory(
            fld_userid=u.fld_id,
            fld_old_password_hash=u.fld_password_hash,
            fld_changed_at=now,
            fld_is_active=True,
            fld_is_deleted=False,
            fld_created_at=now,
            fld_updated_at=now,
        )
    )
    from app.features.auth.service import hash_password

    u.fld_password_hash = hash_password(body.new_password)
    db.commit()
    return {"ok": True}


@router.get("/preferences", response_model=UserPreferenceOut)
def get_preferences(
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user),
):
    row = _get_or_create_preferences(db, current_user.fld_id)
    return UserPreferenceOut(theme=row.fld_theme if row.fld_theme in {"light", "dark", "system"} else "system")


@router.put("/preferences", response_model=UserPreferenceOut)
def update_preferences(
    body: UserPreferenceUpdate,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user),
):
    row = _get_or_create_preferences(db, current_user.fld_id)
    row.fld_theme = body.theme
    db.commit()
    db.refresh(row)
    return UserPreferenceOut(theme=row.fld_theme)


@router.get("/sessions", response_model=list[SessionInfo])
def list_sessions(db: Session = Depends(get_db), current_user: UserAccount = Depends(get_current_user)):
    rows = (
        db.query(UserLoginHistory)
        .filter(
            UserLoginHistory.fld_userid == current_user.fld_id,
            UserLoginHistory.fld_is_active.is_(True),
            UserLoginHistory.fld_is_deleted.is_(False),
        )
        .order_by(UserLoginHistory.fld_login_time.desc())
        .limit(3)
        .all()
    )
    return [
        SessionInfo(
            fld_login_id=s.fld_login_id,
            fld_login_time=s.fld_login_time,
            fld_ip_address=s.fld_ip_address,
            fld_device_info=s.fld_device_info,
            fld_last_login_at=s.fld_last_login_at,
        )
        for s in rows
    ]


@router.delete("/sessions/{login_id}")
def revoke_session(
    login_id: str,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user),
):
    row = (
        db.query(UserLoginHistory)
        .filter(UserLoginHistory.fld_login_id == login_id, UserLoginHistory.fld_userid == current_user.fld_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")
    row.fld_is_active = False
    db.commit()
    return {"ok": True}


@router.delete("/sessions")
def revoke_all_other_sessions(
    request: Request,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user),
):
    # Best-effort: revoke all active sessions for user. (Exclude-current requires reading hashed cookie token;
    # we keep it simple for now and revoke all.)
    _ = request
    q = (
        db.query(UserLoginHistory)
        .filter(
            UserLoginHistory.fld_userid == current_user.fld_id,
            UserLoginHistory.fld_is_active.is_(True),
            UserLoginHistory.fld_is_deleted.is_(False),
        )
        .all()
    )
    for row in q:
        row.fld_is_active = False
    db.commit()
    return {"ok": True, "count": len(q)}
