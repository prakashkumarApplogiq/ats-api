from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

import sqlalchemy as sa
from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Requisition(Base):
    __tablename__ = "tbl_requisitions"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_req_code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    fld_job_title: Mapped[str] = mapped_column(String(200), nullable=False)
    fld_company_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("tbl_companies.fld_id"), nullable=True
    )
    fld_industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fld_employment_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_work_mode: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_no_of_openings: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    fld_priority: Mapped[str] = mapped_column(String(20), nullable=False, default="Medium")
    fld_status: Mapped[str] = mapped_column(String(30), nullable=False, default="Draft")
    fld_raised_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("tbl_users.fld_id"), nullable=True
    )
    fld_approved_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("tbl_users.fld_id"), nullable=True
    )
    fld_approval_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_job_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_required_skills: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_preferred_skills: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_experience_min: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    fld_experience_max: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    fld_ctc_min: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    fld_ctc_max: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    fld_open_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    fld_close_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    fld_account_manager_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("tbl_users.fld_id"), nullable=True
    )
    fld_interview_levels: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_draft_notes_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_draft_docs_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_created_job_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("tbl_jobs.fld_id"), nullable=True
    )
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)
