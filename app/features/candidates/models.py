from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, ForeignKey, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base


class Candidate(Base):
    __tablename__ = "tbl_candidates"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_candidate_code: Mapped[str | None] = mapped_column(String(50), nullable=True, unique=True, index=True)
    fld_created_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("tbl_users.fld_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    fld_first_name: Mapped[str] = mapped_column(String(100), nullable=True)
    fld_last_name: Mapped[str] = mapped_column(String(100), nullable=True)
    fld_email: Mapped[str] = mapped_column(String(150), nullable=True)
    fld_phone: Mapped[str] = mapped_column(String(20), nullable=True)
    fld_alternate_phone: Mapped[str] = mapped_column(String(20), nullable=True)
    fld_dob: Mapped[date | None] = mapped_column(Date, nullable=True)
    fld_gender: Mapped[str] = mapped_column(String(20), nullable=True)
    fld_linkedin_url: Mapped[str] = mapped_column(Text, nullable=True)
    fld_github_url: Mapped[str] = mapped_column(Text, nullable=True)
    fld_total_experience: Mapped[float] = mapped_column(Numeric(10, 2), nullable=True)
    fld_current_company: Mapped[str] = mapped_column(String(150), nullable=True)
    fld_current_designation: Mapped[str] = mapped_column(String(150), nullable=True)
    fld_current_ctc: Mapped[float] = mapped_column(Numeric(10, 2), nullable=True)
    fld_expected_ctc: Mapped[float] = mapped_column(Numeric(10, 2), nullable=True)
    fld_notice_period: Mapped[int] = mapped_column(Integer, nullable=True)
    fld_current_location: Mapped[str] = mapped_column(String(150), nullable=True)
    fld_preferred_location: Mapped[str] = mapped_column(String(150), nullable=True)
    fld_work_authorization: Mapped[str] = mapped_column(String(100), nullable=True)
    fld_summary: Mapped[str] = mapped_column(Text, nullable=True)
    fld_status: Mapped[str] = mapped_column(String(50), nullable=True)
    fld_source: Mapped[str] = mapped_column(String(30), nullable=True)
    fld_profile_image: Mapped[str] = mapped_column(Text, nullable=True)
    # JSON array as text "[f1,f2,...]" (768 floats) for Gemini + pgvector cast on Postgres
    fld_search_embedding: Mapped[str | None] = mapped_column(Text, nullable=True)

    fld_is_deleted: Mapped[bool] = mapped_column(default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    skills: Mapped[list[CandidateSkill]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    experience: Mapped[list[CandidateExperience]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    education: Mapped[list[CandidateEducation]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    documents: Mapped[list[CandidateDocument]] = relationship(back_populates="candidate", cascade="all, delete-orphan")


class CandidateSkill(Base):
    __tablename__ = "tbl_candidate_skills"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_candidate_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tbl_candidates.fld_id"), nullable=False, index=True
    )
    fld_skill_name: Mapped[str] = mapped_column(String(100), nullable=True)
    fld_experience_years: Mapped[float] = mapped_column(Numeric(10, 2), nullable=True)
    fld_proficiency: Mapped[str] = mapped_column(String(50), nullable=True)

    fld_is_deleted: Mapped[bool] = mapped_column(default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    candidate: Mapped[Candidate] = relationship(back_populates="skills")


class CandidateExperience(Base):
    __tablename__ = "tbl_candidate_experience"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_candidate_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tbl_candidates.fld_id"), nullable=False, index=True
    )
    fld_company_name: Mapped[str] = mapped_column(Text, nullable=True)
    fld_designation: Mapped[str] = mapped_column(Text, nullable=True)
    fld_start_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    fld_end_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    fld_responsibilities: Mapped[str] = mapped_column(Text, nullable=True)

    fld_is_deleted: Mapped[bool] = mapped_column(default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    candidate: Mapped[Candidate] = relationship(back_populates="experience")


class CandidateEducation(Base):
    __tablename__ = "tbl_candidate_education"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_candidate_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tbl_candidates.fld_id"), nullable=False, index=True
    )
    fld_degree: Mapped[str] = mapped_column(String(150), nullable=True)
    fld_institution: Mapped[str] = mapped_column(String(150), nullable=True)
    fld_year_of_passing: Mapped[int] = mapped_column(Integer, nullable=True)

    fld_is_deleted: Mapped[bool] = mapped_column(default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    candidate: Mapped[Candidate] = relationship(back_populates="education")


class CandidateDocument(Base):
    __tablename__ = "tbl_candidate_documents"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_candidate_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tbl_candidates.fld_id"), nullable=False, index=True
    )
    fld_document_type: Mapped[str] = mapped_column(String(50), nullable=True)
    fld_file_url: Mapped[str] = mapped_column(Text, nullable=True)
    fld_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    fld_extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_extracted_fields_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    fld_embedding: Mapped[str | None] = mapped_column(Text, nullable=True)

    fld_is_deleted: Mapped[bool] = mapped_column(default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    candidate: Mapped[Candidate] = relationship(back_populates="documents")

