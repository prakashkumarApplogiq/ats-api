from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TalentPool(Base):
    __tablename__ = "tbl_talent_pools"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_users.fld_id"), nullable=False, index=True)
    fld_name: Mapped[str] = mapped_column(String(200), nullable=False)
    fld_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class TalentPoolMember(Base):
    __tablename__ = "tbl_talent_pool_members"
    __table_args__ = (UniqueConstraint("fld_pool_id", "fld_candidate_id", name="uq_pool_candidate"),)

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_pool_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_talent_pools.fld_id"), nullable=False, index=True)
    fld_candidate_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_candidates.fld_id"), nullable=False, index=True)
    fld_added_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("tbl_users.fld_id"), nullable=True)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
