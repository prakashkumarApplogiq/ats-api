from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.features.audit.models import AuditLog


class AuditService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _json_safe(value: dict | None) -> dict:
        # Ensure JSONB payload contains only JSON-serializable primitives.
        # Callers often pass Pydantic model dumps containing UUID/date/Decimal/etc.
        from fastapi.encoders import jsonable_encoder

        if not value:
            return {}
        encoded = jsonable_encoder(value)
        return encoded if isinstance(encoded, dict) else {"value": encoded}

    def write(
        self,
        *,
        actor_email: str,
        action: str,
        entity: str,
        entity_id: str,
        before: dict | None = None,
        after: dict | None = None,
    ) -> AuditLog:
        log = AuditLog(
            actor_email=actor_email or "",
            action=action,
            entity=entity,
            entity_id=entity_id or "",
            before=self._json_safe(before),
            after=self._json_safe(after),
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def list(
        self,
        entity: str | None,
        limit: int,
        offset: int,
        actor_email: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> tuple[list[AuditLog], int]:
        from datetime import datetime, timezone
        stmt = self.db.query(AuditLog)
        if entity:
            stmt = stmt.filter(AuditLog.entity == entity)
        if actor_email:
            stmt = stmt.filter(AuditLog.actor_email.ilike(f"%{actor_email}%"))
        if date_from:
            try:
                dt = datetime.fromisoformat(date_from)
                stmt = stmt.filter(AuditLog.created_at >= dt)
            except ValueError:
                pass
        if date_to:
            try:
                dt = datetime.fromisoformat(date_to)
                stmt = stmt.filter(AuditLog.created_at <= dt)
            except ValueError:
                pass
        total = stmt.count()
        items = stmt.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()
        return items, total

