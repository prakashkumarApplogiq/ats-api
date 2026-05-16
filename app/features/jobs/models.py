from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

import sqlalchemy as sa
from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base


class Job(Base):
    __tablename__ = "tbl_jobs"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_company_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("tbl_companies.fld_id"), nullable=True, index=True
    )
    fld_job_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fld_job_code: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    fld_job_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_required_skills: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_preferred_skills: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_experience_min: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    fld_experience_max: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    fld_ctc_min: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    fld_ctc_max: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    fld_location: Mapped[str | None] = mapped_column(String(150), nullable=True)
    fld_work_mode: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_employment_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_no_of_positions: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fld_open_positions: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fld_priority: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_open_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    fld_close_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    fld_account_manager_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    fld_assigned_recruiter_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    fld_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_interview_levels: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class JobStage(Base):
    __tablename__ = "tbl_job_stages"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_job_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_jobs.fld_id"), nullable=False, index=True)
    fld_stage_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_stage_order: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fld_is_default: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class CandidateSubmission(Base):
    __tablename__ = "tbl_candidate_submissions"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_candidate_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("tbl_candidates.fld_id"), nullable=True, index=True
    )
    fld_job_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_jobs.fld_id"), nullable=False, index=True)
    fld_submitted_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    fld_submitted_to: Mapped[str | None] = mapped_column(String(150), nullable=True)
    fld_submission_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fld_status: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    fld_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class JobActivity(Base):
    __tablename__ = "tbl_job_activity"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_job_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_jobs.fld_id"), nullable=False, index=True)
    fld_action: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class JobNote(Base):
    __tablename__ = "tbl_job_notes"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_job_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_jobs.fld_id"), nullable=False, index=True)
    fld_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class JobDocument(Base):
    __tablename__ = "tbl_job_documents"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_job_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_jobs.fld_id"), nullable=False, index=True)
    fld_document_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_file_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class JobTag(Base):
    __tablename__ = "tbl_job_tags"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_tag_name: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)


class JobTagMapping(Base):
    __tablename__ = "tbl_job_tag_mapping"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_job_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_jobs.fld_id"), nullable=False, index=True)
    fld_tag_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_job_tags.fld_id"), nullable=False, index=True)
