from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.features.notifications.models import Notification
from app.features.notifications.realtime import notification_payload, notification_ws_hub
from app.features.settings.service import SettingsService


def _notification_pref_key(notif_type: str) -> str | None:
    raw = (notif_type or "").strip().lower().replace("-", "_").replace(".", "_")
    aliases = {
        "new_application": "new_application",
        "application": "new_application",
        "candidate_submitted": "new_application",
        "interview": "interview_scheduled",
        "interview_scheduled": "interview_scheduled",
        "offer": "offer_sent",
        "offer_sent": "offer_sent",
        "offer_released": "offer_sent",
        "job_expiring": "job_expiring",
        "job_expiry": "job_expiring",
        "candidate_hired": "candidate_hired",
        "hired": "candidate_hired",
        "task_assigned": "task_assigned",
        "task_approved": "task_approved",
        "task_rejected": "task_approved",
        "job_created": "job_created",
        "requisition_submitted": "requisition_submitted",
        "requisition_approved": "requisition_approved",
        "requisition_rejected": "requisition_approved",
        "candidate_progress": "candidate_progress",
        "team_assigned": "team_assigned",
        "task_approval_requested": "task_approved",
    }
    if raw in aliases:
        return aliases[raw]
    if raw.startswith("interview"):
        return "interview_scheduled"
    if raw.startswith("offer"):
        return "offer_sent"
    if raw.startswith("task_assigned"):
        return "task_assigned"
    if raw.startswith("task_approved") or raw.startswith("task_rejected"):
        return "task_approved"
    if raw.startswith("requisition"):
        if "reject" in raw:
            return "requisition_approved"
        if "submit" in raw:
            return "requisition_submitted"
        return "requisition_approved"
    if raw.startswith("job_created") or raw == "job":
        return "job_created"
    if raw.startswith("candidate_progress") or raw.startswith("stage_moved"):
        return "candidate_progress"
    if raw.startswith("team_assigned"):
        return "team_assigned"
    if raw.startswith("candidate_hired") or raw == "hire":
        return "candidate_hired"
    if raw.startswith("job_expir"):
        return "job_expiring"
    return None


class NotificationService:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def admin_user_ids(db: Session) -> list[uuid.UUID]:
        from app.features.users.models import RoleAccess, UserAccount

        return [
            r[0]
            for r in db.query(UserAccount.fld_id)
            .join(RoleAccess, UserAccount.fld_role_id == RoleAccess.fld_role_id)
            .filter(
                RoleAccess.fld_role_name == "Admin",
                RoleAccess.fld_is_deleted.is_(False),
                UserAccount.fld_is_deleted.is_(False),
            )
            .all()
        ]

    def emit(
        self,
        *,
        user_id: uuid.UUID | None,
        notif_type: str,
        title: str,
        message: str | None = None,
        entity: str | None = None,
        entity_id: str | None = None,
        link: str | None = None,
    ) -> Notification | None:
        if not user_id:
            return None
        pref_key = _notification_pref_key(notif_type)
        if pref_key is not None:
            prefs = SettingsService(self.db).get_notifications()
            if prefs.get(pref_key) is False:
                return None
        try:
            since = datetime.now(timezone.utc) - timedelta(minutes=5)
            if entity and entity_id:
                dup = (
                    self.db.query(Notification)
                    .filter(
                        Notification.fld_user_id == user_id,
                        Notification.fld_type == notif_type,
                        Notification.fld_entity == entity,
                        Notification.fld_entity_id == entity_id,
                        Notification.fld_created_at >= since,
                    )
                    .first()
                )
                if dup:
                    return None
            n = Notification(
                fld_user_id=user_id,
                fld_type=notif_type,
                fld_title=title[:200],
                fld_message=message,
                fld_entity=entity,
                fld_entity_id=entity_id,
                fld_link=link[:255] if link else None,
            )
            self.db.add(n)
            self.db.flush()
            notification_ws_hub.broadcast_sync(
                user_id,
                {"type": "notification.created", "notification": notification_payload(n)},
            )
            return n
        except Exception:
            return None

    def emit_bulk(
        self,
        user_ids: list[uuid.UUID],
        *,
        notif_type: str,
        title: str,
        message: str | None = None,
        entity: str | None = None,
        entity_id: str | None = None,
        link: str | None = None,
    ) -> None:
        seen: set[uuid.UUID] = set()
        for uid in user_ids:
            if uid in seen:
                continue
            seen.add(uid)
            self.emit(
                user_id=uid,
                notif_type=notif_type,
                title=title,
                message=message,
                entity=entity,
                entity_id=entity_id,
                link=link,
            )

    def list(
        self,
        user_id: uuid.UUID,
        *,
        unread_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Notification], int]:
        q = self.db.query(Notification).filter(Notification.fld_user_id == user_id)
        if unread_only:
            q = q.filter(Notification.fld_is_read.is_(False))
        total = q.count()
        rows = (
            q.order_by(Notification.fld_created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return rows, total

    def unread_count(self, user_id: uuid.UUID) -> int:
        return (
            self.db.query(func.count(Notification.fld_id))
            .filter(
                Notification.fld_user_id == user_id,
                Notification.fld_is_read.is_(False),
            )
            .scalar()
            or 0
        )

    def mark_read(self, user_id: uuid.UUID, ids: list[uuid.UUID]) -> int:
        if not ids:
            return 0
        now = datetime.now(timezone.utc)
        q = (
            self.db.query(Notification)
            .filter(
                Notification.fld_user_id == user_id,
                Notification.fld_id.in_(ids),
                Notification.fld_is_read.is_(False),
            )
            .all()
        )
        for n in q:
            n.fld_is_read = True
            n.fld_read_at = now
        self.db.commit()
        return len(q)

    def mark_all_read(self, user_id: uuid.UUID) -> int:
        now = datetime.now(timezone.utc)
        rows = (
            self.db.query(Notification)
            .filter(Notification.fld_user_id == user_id, Notification.fld_is_read.is_(False))
            .all()
        )
        for n in rows:
            n.fld_is_read = True
            n.fld_read_at = now
        self.db.commit()
        return len(rows)
