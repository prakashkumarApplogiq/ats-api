from __future__ import annotations

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base


class Company(Base):
    __tablename__ = "tbl_companies"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)

    fld_company_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fld_display_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fld_company_code: Mapped[str | None] = mapped_column(String(50), nullable=True, unique=True, index=True)

    fld_email: Mapped[str | None] = mapped_column(String(150), nullable=True)
    fld_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    fld_website: Mapped[str | None] = mapped_column(Text, nullable=True)

    fld_industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_company_size: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_founded_year: Mapped[int | None] = mapped_column(Integer, nullable=True)

    fld_address_line1: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_address_line2: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_pincode: Mapped[str | None] = mapped_column(String(20), nullable=True)

    fld_account_manager_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    fld_sales_owner_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)

    fld_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_source: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_description: Mapped[str | None] = mapped_column(Text, nullable=True)

    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        "fld_created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        "fld_updated_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    contacts: Mapped[list["CompanyContact"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    documents: Mapped[list["CompanyDocument"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    agreements: Mapped[list["CompanyAgreement"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    notes: Mapped[list["CompanyNote"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    activity: Mapped[list["CompanyActivity"]] = relationship(back_populates="company", cascade="all, delete-orphan")


class CompanyContact(Base):
    __tablename__ = "tbl_company_contacts"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_companies.fld_id"), nullable=False, index=True)
    fld_first_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_last_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_email: Mapped[str | None] = mapped_column(String(150), nullable=True)
    fld_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    fld_designation: Mapped[str | None] = mapped_column(String(150), nullable=True)
    fld_department: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_is_primary: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_linkedin_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    fld_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    company: Mapped["Company"] = relationship(back_populates="contacts")


class CompanyDocument(Base):
    __tablename__ = "tbl_company_documents"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_companies.fld_id"), nullable=False, index=True)
    fld_document_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_file_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    fld_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    company: Mapped["Company"] = relationship(back_populates="documents")


class CompanyAgreement(Base):
    __tablename__ = "tbl_company_agreements"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_companies.fld_id"), nullable=False, index=True)
    fld_agreement_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_start_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    fld_end_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    fld_billing_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_rate: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    fld_document_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    fld_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    company: Mapped["Company"] = relationship(back_populates="agreements")


class CompanyNote(Base):
    __tablename__ = "tbl_company_notes"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_companies.fld_id"), nullable=False, index=True)
    fld_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    fld_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    company: Mapped["Company"] = relationship(back_populates="notes")


class CompanyActivity(Base):
    __tablename__ = "tbl_company_activity"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_companies.fld_id"), nullable=False, index=True)
    fld_action: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    fld_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    company: Mapped["Company"] = relationship(back_populates="activity")

