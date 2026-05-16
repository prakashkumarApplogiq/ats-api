from __future__ import annotations

from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.features.auth.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    MeResponse,
    ResetPasswordRequest,
    TokenPair,
)
from app.features.auth.service import AuthService
from app.features.users.models import UserAccount
from app.shared.db import get_db


router = APIRouter()

def _public_url(request: Request, path: str | None) -> str | None:
    if not path:
        return None
    if path.startswith("/"):
        return str(request.base_url).rstrip("/") + path
    return path


def get_current_user(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
) -> UserAccount:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    try:
        user_uuid = uuid.UUID(str(user_id))
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = (
        db.query(UserAccount)
        .filter(
            UserAccount.fld_id == user_uuid,
            UserAccount.fld_is_active.is_(True),
            UserAccount.fld_is_deleted.is_(False),
        )
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return user


@router.post("/login", response_model=TokenPair)
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    svc = AuthService(db)
    svc.ensure_seed_users()
    user = svc.get_user_by_email(body.email)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if not user.fld_is_active or user.fld_is_deleted:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if user.fld_lockout_until:
        lock = user.fld_lockout_until
        if lock.tzinfo is None:
            lock = lock.replace(tzinfo=timezone.utc)
        else:
            lock = lock.astimezone(timezone.utc)
        if lock > datetime.now(timezone.utc):
            raise HTTPException(status_code=423, detail="Account locked")

    authed = svc.authenticate(body.email, body.password)
    if not authed:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access, refresh = svc.start_session(
        user=authed,
        ip_address=getattr(request.client, "host", "") or "",
        user_agent=request.headers.get("user-agent"),
        device_info=request.headers.get("sec-ch-ua"),
    )
    # refresh cookie
    response.set_cookie(
        key="refresh_token",
        value=refresh,
        httponly=True,
        samesite="strict",
        max_age=settings.refresh_token_days * 24 * 3600,
        secure=False if settings.env == "local" else True,
        path="/",
    )
    return TokenPair(access_token=access)


@router.post("/logout")
def logout(
    response: Response,
    db: Session = Depends(get_db),
    current_user: UserAccount = Depends(get_current_user),
):
    svc = AuthService(db)
    svc.logout(current_user.fld_id)
    response.delete_cookie(key="refresh_token", path="/")
    return {"ok": True}


@router.post("/refresh", response_model=TokenPair)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")
    svc = AuthService(db)
    try:
        _user, access, new_refresh = svc.rotate_refresh(token)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
    response.set_cookie(
        key="refresh_token",
        value=new_refresh,
        httponly=True,
        samesite="strict",
        max_age=settings.refresh_token_days * 24 * 3600,
        secure=False if settings.env == "local" else True,
        path="/",
    )
    return TokenPair(access_token=access)


@router.post("/forgot-password")
def forgot_password(body: ForgotPasswordRequest, db: Session = Depends(get_db)):
    svc = AuthService(db)
    user = svc.get_user_by_email(body.email)
    if user and user.fld_is_active and not user.fld_is_deleted:
        # In real env we'd email it; for now we just create it.
        svc.create_password_reset_otp(user)
    return {"ok": True}


@router.post("/reset-password")
def reset_password(body: ResetPasswordRequest, db: Session = Depends(get_db)):
    svc = AuthService(db)
    try:
        svc.reset_password_with_otp(body.token, body.new_password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"ok": True}


@router.get("/me", response_model=MeResponse)
def me(request: Request, db: Session = Depends(get_db), authorization: str | None = Header(default=None)):
    user = get_current_user(db=db, authorization=authorization)
    return MeResponse(
        fld_id=user.fld_id,
        fld_employee_id=user.fld_employee_id,
        fld_email=user.fld_email,
        fld_firstname=user.fld_firstname,
        fld_lastname=user.fld_lastname,
        fld_mobile=user.fld_mobile,
        fld_address=user.fld_address,
        fld_profile_picture=_public_url(request, user.fld_profile_picture),
        fld_is_active=user.fld_is_active,
        fld_role_id=user.fld_role_id,
        role_name=user.role.fld_role_name if user.role else "",
        fld_department_id=user.fld_department_id,
        department_name=user.department.fld_department_name if user.department else "",
        fld_city_id=user.fld_city_id,
        city_name=user.city.fld_city_name if user.city else "",
        fld_last_login_at=user.fld_last_login_at,
        fld_created_at=user.fld_created_at,
    )

