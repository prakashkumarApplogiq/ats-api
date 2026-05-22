from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel


class TaskBase(BaseModel):
    fld_title: str
    fld_description: str | None = None
    fld_task_type: str | None = None
    fld_assigned_to: UUID | None = None
    fld_related_job_id: UUID | None = None
    fld_related_candidate_id: UUID | None = None
    fld_due_date: date | None = None
    fld_priority: str | None = "Medium"
    fld_status: str | None = "Pending"
    fld_approval_required: bool = False
    fld_created_by: UUID | None = None


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    fld_title: str | None = None
    fld_description: str | None = None
    fld_task_type: str | None = None
    fld_assigned_to: UUID | None = None
    fld_related_job_id: UUID | None = None
    fld_related_candidate_id: UUID | None = None
    fld_due_date: date | None = None
    fld_priority: str | None = None
    fld_status: str | None = None
    fld_approval_required: bool | None = None


class TaskApproveReject(BaseModel):
    fld_approval_notes: str | None = None
    # Client may send it, but server derives approver from auth context.
    fld_approved_by: UUID | None = None


class TaskOut(TaskBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_approved_by: UUID | None = None
    fld_approval_notes: str | None = None
    fld_created_at: datetime
    fld_updated_at: datetime
    assigned_to_name: str | None = None
    assigned_to_profile_picture: str | None = None
    related_job_title: str | None = None


class TaskList(BaseModel):
    data: list[TaskOut]
    total: int
