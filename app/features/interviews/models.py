from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Interview(Base):
    __tablename__ = "tbl_interviews"

    fld_id: Mapped[uuid.UUID] = mapped_column(
        "fld_id", __import__("sqlalchemy").Uuid, primary_key=True, default=uuid.uuid4
    )
    fld_job_id: Mapped[uuid.UUID | None] = mapped_column(
        __import__("sqlalchemy").Uuid,
        ForeignKey("tbl_jobs.fld_id", ondelete="SET NULL"),
        nullable=True,
    )
    fld_candidate_id: Mapped[uuid.UUID | None] = mapped_column(
        __import__("sqlalchemy").Uuid,
        ForeignKey("tbl_candidates.fld_id", ondelete="SET NULL"),
        nullable=True,
    )
    fld_interviewer_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    fld_scheduled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    fld_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    fld_interview_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_mode: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_status: Mapped[str | None] = mapped_column(String(50), nullable=True, default="Scheduled")
    fld_result: Mapped[str | None] = mapped_column(String(20), nullable=True)
    fld_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_created_by: Mapped[uuid.UUID | None] = mapped_column(
        __import__("sqlalchemy").Uuid,
        ForeignKey("tbl_users.fld_id", ondelete="SET NULL"),
        nullable=True,
    )
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
