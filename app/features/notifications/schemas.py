from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class NotificationOut(BaseModel):
    fld_id: str
    fld_user_id: str

    @field_validator("fld_id", "fld_user_id", mode="before")
    @classmethod
    def _coerce_uuid_to_str(cls, v: object) -> object:
        if isinstance(v, UUID):
            return str(v)
        return v
    fld_type: str
    fld_title: str
    fld_message: str | None = None
    fld_entity: str | None = None
    fld_entity_id: str | None = None
    fld_link: str | None = None
    fld_is_read: bool
    fld_read_at: datetime | None = None
    fld_created_at: datetime

    model_config = {"from_attributes": True}


class NotificationList(BaseModel):
    data: list[NotificationOut]
    total: int


class MarkReadRequest(BaseModel):
    ids: list[UUID] = Field(default_factory=list, min_length=1, max_length=200)


class UnreadCountOut(BaseModel):
    unread: int
