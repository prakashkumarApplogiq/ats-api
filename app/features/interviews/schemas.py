from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class InterviewBase(BaseModel):
    fld_job_id: UUID | None = None
    fld_candidate_id: UUID | None = None
    fld_interviewer_name: str | None = None
    fld_scheduled_at: datetime | None = None
    fld_duration_minutes: int | None = 60
    fld_interview_type: str | None = None
    fld_mode: str | None = None
    fld_status: str | None = "Scheduled"
    fld_result: str | None = None
    fld_notes: str | None = None
    fld_feedback: str | None = None
    fld_created_by: UUID | None = None


class InterviewCreate(InterviewBase):
    pass


class InterviewUpdate(InterviewBase):
    pass


class InterviewOut(InterviewBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_created_at: datetime
    fld_updated_at: datetime
    job_title: str | None = None
    candidate_name: str | None = None
    fld_rating: float | None = None


class InterviewList(BaseModel):
    data: list[InterviewOut]
    total: int
