from __future__ import annotations

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base


class Industry(Base):
    __tablename__ = "tbl_industries"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    fld_is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=True)
    fld_is_deleted: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    fld_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

