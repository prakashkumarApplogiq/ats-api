from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

import sqlalchemy as sa
from sqlalchemy import Date, DateTime, Integer, String, JSON
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base


class OnboardingRecord(Base):
    __tablename__ = "tbl_hr_onboarding"

    id: Mapped[uuid.UUID] = mapped_column("fld_id", Uuid, primary_key=True, default=uuid.uuid4)
    candidate_name: Mapped[str] = mapped_column("fld_candidate_name", String(200), nullable=False)
    role: Mapped[str] = mapped_column("fld_role", String(200), nullable=False, default="")
    company: Mapped[str] = mapped_column("fld_company", String(200), nullable=False, default="")
    joining_date: Mapped[date | None] = mapped_column("fld_joining_date", Date, nullable=True)

    progress_percent: Mapped[int] = mapped_column("fld_progress_percent", Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(
        "fld_status", String(20), nullable=False, default="Pending"
    )  # Pending/In Progress/Completed
    hr_owner: Mapped[str] = mapped_column("fld_hr_owner", String(200), nullable=False, default="")
    checklist_state: Mapped[list[dict] | None] = mapped_column("fld_checklist_state", JSON, nullable=True)

    is_deleted: Mapped[bool] = mapped_column("fld_is_deleted", sa.Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        "fld_created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        "fld_updated_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class OffboardingRecord(Base):
    __tablename__ = "tbl_hr_offboarding"

    id: Mapped[uuid.UUID] = mapped_column("fld_id", Uuid, primary_key=True, default=uuid.uuid4)
    employee_name: Mapped[str] = mapped_column("fld_employee_name", String(200), nullable=False)
    role: Mapped[str] = mapped_column("fld_role", String(200), nullable=False, default="")
    company: Mapped[str] = mapped_column("fld_company", String(200), nullable=False, default="")
    exit_date: Mapped[date | None] = mapped_column("fld_exit_date", Date, nullable=True)

    reason: Mapped[str] = mapped_column("fld_reason", String(200), nullable=False, default="")
    progress_percent: Mapped[int] = mapped_column("fld_progress_percent", Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column("fld_status", String(20), nullable=False, default="Pending")
    rehire_eligible: Mapped[str] = mapped_column(
        "fld_rehire_eligible", String(10), nullable=False, default="No"
    )  # Yes/No
    checklist_state: Mapped[list[dict] | None] = mapped_column("fld_checklist_state", JSON, nullable=True)

    is_deleted: Mapped[bool] = mapped_column("fld_is_deleted", sa.Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        "fld_created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        "fld_updated_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

