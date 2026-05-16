from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Notification(Base):
    __tablename__ = "tbl_notifications"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tbl_users.fld_id", ondelete="CASCADE"), nullable=False, index=True
    )
    fld_type: Mapped[str] = mapped_column(String(40), nullable=False)
    fld_title: Mapped[str] = mapped_column(String(200), nullable=False)
    fld_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_entity: Mapped[str | None] = mapped_column(String(40), nullable=True)
    fld_entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    fld_link: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fld_is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fld_read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
