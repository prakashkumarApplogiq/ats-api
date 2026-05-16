from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class AuditLogOut(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    actor_email: str
    action: str
    entity: str
    entity_id: str
    before: dict
    after: dict
    created_at: datetime


class AuditLogList(BaseModel):
    model_config = {"from_attributes": True}

    items: list[AuditLogOut]
    total: int

