from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SavedSearch(Base):
    __tablename__ = "tbl_saved_searches"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_users.fld_id"), nullable=False, index=True)
    fld_name: Mapped[str] = mapped_column(String(200), nullable=False)
    fld_query_json: Mapped[dict] = mapped_column(JSONB().with_variant(JSON(), "sqlite"), nullable=False)
    fld_last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )
