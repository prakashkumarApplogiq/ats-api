from __future__ import annotations

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class RequisitionOut(BaseModel):
    model_config = {"from_attributes": True}

    fld_id: UUID
    fld_req_code: str
    fld_job_title: str
    fld_company_id: Optional[UUID] = None
    company_name: Optional[str] = None
    fld_industry: Optional[str] = None
    fld_location: Optional[str] = None
    fld_employment_type: Optional[str] = None
    fld_work_mode: Optional[str] = None
    fld_no_of_openings: int
    fld_priority: str
    fld_status: str
    fld_raised_by: Optional[UUID] = None
    raised_by_name: Optional[str] = None
    fld_approved_by: Optional[UUID] = None
    fld_approval_notes: Optional[str] = None
    fld_job_description: Optional[str] = None
    fld_required_skills: Optional[str] = None
    fld_preferred_skills: Optional[str] = None
    fld_experience_min: Optional[float] = None
    fld_experience_max: Optional[float] = None
    fld_ctc_min: Optional[float] = None
    fld_ctc_max: Optional[float] = None
    fld_open_date: Optional[date] = None
    fld_close_date: Optional[date] = None
    fld_account_manager_id: Optional[UUID] = None
    fld_interview_levels: Optional[str] = None
    fld_draft_notes_json: Optional[str] = None
    fld_draft_docs_json: Optional[str] = None
    fld_created_job_id: Optional[UUID] = None
    created_job_code: Optional[str] = None
    fld_created_at: datetime
    fld_updated_at: datetime


class RequisitionCreate(BaseModel):
    fld_job_title: str
    fld_company_id: Optional[UUID] = None
    fld_industry: Optional[str] = None
    fld_location: Optional[str] = None
    fld_employment_type: Optional[str] = None
    fld_work_mode: Optional[str] = None
    fld_no_of_openings: int = 1
    fld_priority: str = "medium"
    fld_job_description: Optional[str] = None
    fld_required_skills: Optional[str] = None
    fld_preferred_skills: Optional[str] = None
    fld_experience_min: Optional[float] = None
    fld_experience_max: Optional[float] = None
    fld_ctc_min: Optional[float] = None
    fld_ctc_max: Optional[float] = None
    fld_open_date: Optional[date] = None
    fld_close_date: Optional[date] = None
    fld_account_manager_id: Optional[UUID] = None
    fld_interview_levels: Optional[str] = None
    fld_draft_notes_json: Optional[str] = None
    fld_draft_docs_json: Optional[str] = None


class RequisitionUpdate(BaseModel):
    fld_job_title: Optional[str] = None
    fld_company_id: Optional[UUID] = None
    fld_industry: Optional[str] = None
    fld_location: Optional[str] = None
    fld_employment_type: Optional[str] = None
    fld_work_mode: Optional[str] = None
    fld_no_of_openings: Optional[int] = None
    fld_priority: Optional[str] = None
    fld_status: Optional[str] = None
    fld_job_description: Optional[str] = None
    fld_required_skills: Optional[str] = None
    fld_preferred_skills: Optional[str] = None
    fld_experience_min: Optional[float] = None
    fld_experience_max: Optional[float] = None
    fld_ctc_min: Optional[float] = None
    fld_ctc_max: Optional[float] = None
    fld_open_date: Optional[date] = None
    fld_close_date: Optional[date] = None
    fld_account_manager_id: Optional[UUID] = None
    fld_interview_levels: Optional[str] = None
    fld_draft_notes_json: Optional[str] = None
    fld_draft_docs_json: Optional[str] = None


class ApproveBody(BaseModel):
    notes: Optional[str] = None


class RequisitionList(BaseModel):
    data: list[RequisitionOut]
    total: int
