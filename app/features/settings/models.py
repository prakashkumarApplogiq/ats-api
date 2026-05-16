from __future__ import annotations

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base


class SystemSetting(Base):
    """Key-value store for system-wide configuration (e.g. job_id_prefix)."""

    __tablename__ = "tbl_system_settings"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_key: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    fld_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    fld_description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class GlobalPipelineStage(Base):
    """Global pipeline stages configured by admin; copied to jobs on creation."""

    __tablename__ = "tbl_pipeline_stages"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_stage_name: Mapped[str] = mapped_column(String(100), nullable=False)
    fld_stage_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    fld_is_mandatory: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_color: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
