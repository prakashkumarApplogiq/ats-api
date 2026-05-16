from __future__ import annotations

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import DateTime, JSON, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base

JSON_OBJ = JSON().with_variant(JSONB, "postgresql")


class AuditLog(Base):
    __tablename__ = "tbl_audit_logs"

    id: Mapped[uuid.UUID] = mapped_column("fld_id", Uuid, primary_key=True, default=uuid.uuid4)

    actor_email: Mapped[str] = mapped_column("fld_actor_email", String(320), nullable=False, default="")
    action: Mapped[str] = mapped_column(
        "fld_action", String(50), nullable=False
    )  # create/update/delete/search/match

    entity: Mapped[str] = mapped_column(
        "fld_entity", String(50), nullable=False
    )  # candidate/job/company/onboarding/etc
    entity_id: Mapped[str] = mapped_column("fld_entity_id", String(64), nullable=False, default="")

    before: Mapped[dict] = mapped_column("fld_before", JSON_OBJ, nullable=False, default=dict)
    after: Mapped[dict] = mapped_column("fld_after", JSON_OBJ, nullable=False, default=dict)

    is_deleted: Mapped[bool] = mapped_column("fld_is_deleted", sa.Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        "fld_created_at", DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

