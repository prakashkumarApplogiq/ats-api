from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Task(Base):
    __tablename__ = "tbl_tasks"

    fld_id: Mapped[uuid.UUID] = mapped_column(
        __import__("sqlalchemy").Uuid, primary_key=True, default=uuid.uuid4
    )
    fld_title: Mapped[str] = mapped_column(String(200), nullable=False)
    fld_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_task_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        __import__("sqlalchemy").Uuid,
        ForeignKey("tbl_users.fld_id", ondelete="SET NULL"),
        nullable=True,
    )
    fld_related_job_id: Mapped[uuid.UUID | None] = mapped_column(
        __import__("sqlalchemy").Uuid,
        ForeignKey("tbl_jobs.fld_id", ondelete="SET NULL"),
        nullable=True,
    )
    fld_related_candidate_id: Mapped[uuid.UUID | None] = mapped_column(
        __import__("sqlalchemy").Uuid,
        ForeignKey("tbl_candidates.fld_id", ondelete="SET NULL"),
        nullable=True,
    )
    fld_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    fld_priority: Mapped[str | None] = mapped_column(String(50), nullable=True, default="Medium")
    fld_status: Mapped[str | None] = mapped_column(String(50), nullable=True, default="Pending")
    fld_approval_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fld_approved_by: Mapped[uuid.UUID | None] = mapped_column(
        __import__("sqlalchemy").Uuid,
        ForeignKey("tbl_users.fld_id", ondelete="SET NULL"),
        nullable=True,
    )
    fld_approval_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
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
