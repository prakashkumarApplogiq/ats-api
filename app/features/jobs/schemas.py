from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class JobBase(BaseModel):
    fld_company_id: UUID | None = None
    fld_job_title: str | None = Field(default=None, max_length=200)
    fld_job_description: str | None = None
    fld_required_skills: str | None = None
    fld_preferred_skills: str | None = None
    fld_experience_min: float | None = None
    fld_experience_max: float | None = None
    fld_ctc_min: float | None = None
    fld_ctc_max: float | None = None
    fld_location: str | None = Field(default=None, max_length=150)
    fld_work_mode: str | None = Field(default=None, max_length=50)
    fld_employment_type: str | None = Field(default=None, max_length=50)
    fld_no_of_positions: int | None = None
    fld_open_positions: int | None = None
    fld_priority: str | None = Field(default=None, max_length=50)
    fld_status: str | None = Field(default=None, max_length=50)
    fld_open_date: date | None = None
    fld_close_date: date | None = None
    fld_account_manager_id: UUID | None = None
    fld_assigned_recruiter_id: UUID | None = None
    fld_notes: str | None = None
    fld_interview_levels: str | None = None
    fld_created_by: UUID | None = None


class JobCreate(JobBase):
    pass


class JobUpdate(JobBase):
    pass


class JobOut(JobBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_job_code: str | None = None
    fld_created_at: datetime
    fld_updated_at: datetime


class JobListItem(JobOut):
    company_display_name: str | None = None
    industry_display_name: str | None = None
    recruiter_display_name: str | None = None
    recruiter_profile_picture: str | None = None
    account_manager_display_name: str | None = None
    sourced_profiles_count: int = 0
    pipeline_candidate_count: int = 0


class JobList(BaseModel):
    data: list[JobListItem]
    total: int


class JobStageBase(BaseModel):
    fld_job_id: UUID | None = None
    fld_stage_name: str | None = Field(default=None, max_length=100)
    fld_stage_order: int | None = None
    fld_is_default: bool = False


class JobStageCreate(JobStageBase):
    pass


class JobStageUpdate(JobStageBase):
    pass


class JobStageOut(JobStageBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_created_at: datetime
    fld_updated_at: datetime


class JobStageList(BaseModel):
    data: list[JobStageOut]
    total: int


class CandidateSubmissionBase(BaseModel):
    fld_candidate_id: UUID | None = None
    fld_job_id: UUID | None = None
    fld_submitted_by: UUID | None = None
    fld_submitted_to: str | None = Field(default=None, max_length=150)
    fld_submission_date: datetime | None = None
    fld_status: str | None = Field(default=None, max_length=50)
    fld_feedback: str | None = None


class CandidateSubmissionCreate(CandidateSubmissionBase):
    pass


class CandidateSubmissionUpdate(CandidateSubmissionBase):
    pass


class CandidateSubmissionOut(CandidateSubmissionBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_created_at: datetime
    fld_updated_at: datetime


class CandidateJobAssignRequest(BaseModel):
    fld_job_id: UUID
    fld_candidate_id: UUID


class CandidateSubmissionList(BaseModel):
    data: list[CandidateSubmissionOut]
    total: int


class JobActivityBase(BaseModel):
    fld_job_id: UUID | None = None
    fld_action: str | None = Field(default=None, max_length=100)
    fld_description: str | None = None
    fld_created_by: UUID | None = None


class JobActivityCreate(JobActivityBase):
    pass


class JobActivityUpdate(JobActivityBase):
    pass


class JobActivityOut(JobActivityBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_created_at: datetime
    fld_updated_at: datetime


class JobActivityList(BaseModel):
    data: list[JobActivityOut]
    total: int


class JobNoteBase(BaseModel):
    fld_job_id: UUID | None = None
    fld_note: str | None = None
    fld_created_by: UUID | None = None


class JobNoteCreate(JobNoteBase):
    pass


class JobNoteUpdate(JobNoteBase):
    pass


class JobNoteOut(JobNoteBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_created_at: datetime
    fld_updated_at: datetime


class JobNoteList(BaseModel):
    data: list[JobNoteOut]
    total: int


class JobDocumentBase(BaseModel):
    fld_job_id: UUID | None = None
    fld_document_type: str | None = Field(default=None, max_length=50)
    fld_file_url: str | None = None


class JobDocumentCreate(JobDocumentBase):
    pass


class JobDocumentUpdate(JobDocumentBase):
    pass


class JobDocumentOut(JobDocumentBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_created_at: datetime
    fld_updated_at: datetime


class JobDocumentList(BaseModel):
    data: list[JobDocumentOut]
    total: int


class JobTagBase(BaseModel):
    fld_tag_name: str | None = Field(default=None, max_length=100)


class JobTagCreate(JobTagBase):
    pass


class JobTagUpdate(JobTagBase):
    pass


class JobTagOut(JobTagBase):
    model_config = {"from_attributes": True}
    fld_id: UUID


class JobTagList(BaseModel):
    data: list[JobTagOut]
    total: int


class JobTagMappingBase(BaseModel):
    fld_job_id: UUID | None = None
    fld_tag_id: UUID | None = None


class JobTagMappingCreate(JobTagMappingBase):
    pass


class JobTagMappingUpdate(JobTagMappingBase):
    pass


class JobTagMappingOut(JobTagMappingBase):
    model_config = {"from_attributes": True}
    fld_id: UUID


class JobTagMappingList(BaseModel):
    data: list[JobTagMappingOut]
    total: int


class InterviewLevelOut(BaseModel):
    id: str | None = None
    level: str
    status: str | None = None
    interviewer_name: str | None = None
    rating: float | None = None
    result: str | None = None
    feedback: str | None = None


class InterviewLevelUpdate(BaseModel):
    status: str | None = None
    interviewer_name: str | None = None
    rating: float | None = None
    result: str | None = None
    feedback: str | None = None


class BoardCandidateCard(BaseModel):
    submission_id: UUID
    candidate_id: UUID
    name: str
    experience: float | None = None
    current_designation: str | None = None
    key_skills: list[str] = []
    recruiter_name: str | None = None
    location: str | None = None
    status: str | None = None
    feedback: str | None = None
    interview_levels: list[InterviewLevelOut] = []
    last_updated_at: datetime


class BoardStageColumn(BaseModel):
    stage_name: str
    count: int
    candidates: list[BoardCandidateCard]


class JobCandidateListItemOut(BaseModel):
    submission_id: UUID
    candidate_id: UUID
    name: str
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    current_designation: str | None = None
    experience: float | None = None
    status: str | None = None
    submitted_at: datetime | None = None
    last_updated_at: datetime
    key_skills: list[str] = []
    has_resume: bool = False
    interview_levels: list[InterviewLevelOut] = []


class JobCandidateListResponse(BaseModel):
    data: list[JobCandidateListItemOut]
    total: int
    page: int = 1
    page_size: int = 10
    total_pages: int = 1


class CandidateAssignedJobOut(BaseModel):
    submission_id: UUID
    job_id: UUID
    job_title: str | None = None
    company_display_name: str | None = None
    status: str | None = None
    submitted_at: datetime | None = None
    last_updated_at: datetime
    interview_levels: list[InterviewLevelOut] = []
    levels_completed: int = 0
    levels_total: int = 0
    performance_score: int | None = None
    current_level: str | None = None
    current_level_status: str | None = None


class CandidateAssignedJobListResponse(BaseModel):
    data: list[CandidateAssignedJobOut]
    total: int


class CandidateAssignedJobsCountResponse(BaseModel):
    counts: dict[str, int] = {}


class BoardSnapshotResponse(BaseModel):
    job_id: UUID
    stages: list[BoardStageColumn]


class UserOption(BaseModel):
    id: str
    name: str
    email: str
    role: str


class UserOptionList(BaseModel):
    data: list[UserOption]

