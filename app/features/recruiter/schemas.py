from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class NewApplicationItem(BaseModel):
    submission_id: UUID
    candidate_id: UUID
    candidate_name: str
    job_id: UUID
    job_title: str | None = None
    status: str | None = None
    jd_match_score: float | None = None
    assessment_status: str | None = None
    created_at: datetime


class NewApplicationList(BaseModel):
    data: list[NewApplicationItem]
