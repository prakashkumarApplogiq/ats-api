from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import require_roles
from app.features.notifications.realtime import notification_ws_hub
from app.features.notifications.schemas import (
    MarkReadRequest,
    NotificationList,
    NotificationOut,
    UnreadCountOut,
)
from app.features.notifications.service import NotificationService
from app.features.users.models import UserAccount
from app.shared.db import get_db

router = APIRouter()


def _user_from_token(db: Session, token: str) -> UserAccount:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        user_id = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    if not user_id:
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


@router.websocket("/ws")
async def notifications_websocket(websocket: WebSocket):
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008)
        return
    db = next(get_db())
    user = None
    try:
        user = _user_from_token(db, token)
        role_name = user.role.fld_role_name if user.role else ""
        if role_name not in {"Admin", "Recruiter", "Manager"}:
            await websocket.close(code=1008)
            return
        await notification_ws_hub.connect(user.fld_id, websocket)
        await websocket.send_json({"type": "connected"})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    except Exception:
        await websocket.close(code=1011)
    finally:
        if user is not None:
            await notification_ws_hub.disconnect(user.fld_id, websocket)
        db.close()
