from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class CandidateSkillIn(BaseModel):
    model_config = {"from_attributes": True}

    fld_skill_name: str | None = Field(default=None, max_length=100)
    fld_experience_years: float | None = Field(default=None, ge=0, le=80)
    fld_proficiency: str | None = Field(
        default=None,
        max_length=50,
        description="Beginner/Intermediate/Advanced",
    )


class CandidateExperienceIn(BaseModel):
    model_config = {"from_attributes": True}

    # Resume parsers often include bullets/extra context; keep these permissive.
    fld_company_name: str | None = Field(default=None, max_length=500)
    fld_designation: str | None = Field(default=None, max_length=500)
    fld_start_date: date | None = None
    fld_end_date: date | None = None
    fld_responsibilities: str | None = None


class CandidateEducationIn(BaseModel):
    model_config = {"from_attributes": True}

    fld_degree: str | None = Field(default=None, max_length=150)
    fld_institution: str | None = Field(default=None, max_length=150)
    fld_year_of_passing: int | None = Field(default=None, ge=1900, le=2200)


class CandidateBase(BaseModel):
    fld_first_name: str | None = Field(default=None, max_length=100)
    fld_last_name: str | None = Field(default=None, max_length=100)
    fld_email: str | None = Field(default=None, max_length=150)
    fld_phone: str | None = Field(default=None, max_length=20)
    fld_alternate_phone: str | None = Field(default=None, max_length=20)
    fld_dob: date | None = None
    fld_gender: str | None = Field(default=None, max_length=20)
    fld_linkedin_url: str | None = None
    fld_github_url: str | None = None
    fld_total_experience: float | None = Field(default=None, ge=0, le=80)
    fld_current_company: str | None = Field(default=None, max_length=150)
    fld_current_designation: str | None = Field(default=None, max_length=150)
    fld_current_ctc: float | None = Field(default=None, ge=0)
    fld_expected_ctc: float | None = Field(default=None, ge=0)
    fld_notice_period: int | None = Field(default=None, ge=0, le=3650)
    fld_current_location: str | None = Field(default=None, max_length=150)
    fld_preferred_location: str | None = Field(default=None, max_length=150)
    fld_work_authorization: str | None = Field(default=None, max_length=100)
    fld_summary: str | None = None
    fld_status: str | None = Field(default="Sourced", max_length=50)
    fld_source: str | None = Field(default=None, max_length=30)
    fld_profile_image: str | None = None
    fld_created_by: UUID | None = None


class CandidateCreate(CandidateBase):
    # Keep minimal required fields for now; enforce at least a name or email/phone at service layer.
    skills: list[CandidateSkillIn] = Field(default_factory=list)
    experience: list[CandidateExperienceIn] = Field(default_factory=list)
    education: list[CandidateEducationIn] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_ctc(self):
        if (
            self.fld_current_ctc is not None
            and self.fld_expected_ctc is not None
            and self.fld_expected_ctc < self.fld_current_ctc
        ):
            raise ValueError("Expected CTC must be greater than or equal to Current CTC")
        return self


class CandidateUpdate(BaseModel):
    fld_first_name: str | None = Field(default=None, max_length=100)
    fld_last_name: str | None = Field(default=None, max_length=100)
    fld_email: str | None = Field(default=None, max_length=150)
    fld_phone: str | None = Field(default=None, max_length=20)
    fld_alternate_phone: str | None = Field(default=None, max_length=20)
    fld_dob: date | None = None
    fld_gender: str | None = Field(default=None, max_length=20)
    fld_linkedin_url: str | None = None
    fld_github_url: str | None = None
    fld_total_experience: float | None = Field(default=None, ge=0, le=80)
    fld_current_company: str | None = Field(default=None, max_length=150)
    fld_current_designation: str | None = Field(default=None, max_length=150)
    fld_current_ctc: float | None = Field(default=None, ge=0)
    fld_expected_ctc: float | None = Field(default=None, ge=0)
    fld_notice_period: int | None = Field(default=None, ge=0, le=3650)
    fld_current_location: str | None = Field(default=None, max_length=150)
    fld_preferred_location: str | None = Field(default=None, max_length=150)
    fld_work_authorization: str | None = Field(default=None, max_length=100)
    fld_summary: str | None = None
    fld_status: str | None = Field(default=None, max_length=50)
    fld_source: str | None = Field(default=None, max_length=30)

    skills: list[CandidateSkillIn] | None = None
    experience: list[CandidateExperienceIn] | None = None
    education: list[CandidateEducationIn] | None = None

    @model_validator(mode="after")
    def validate_ctc(self):
        if (
            self.fld_current_ctc is not None
            and self.fld_expected_ctc is not None
            and self.fld_expected_ctc < self.fld_current_ctc
        ):
            raise ValueError("Expected CTC must be greater than or equal to Current CTC")
        return self


class CandidateOut(CandidateBase):
    model_config = {"from_attributes": True}

    fld_id: UUID
    fld_candidate_code: str | None = None
    fld_is_deleted: bool
    fld_created_at: datetime
    fld_updated_at: datetime

    # nested details
    skills: list[CandidateSkillIn] = Field(default_factory=list)
    experience: list[CandidateExperienceIn] = Field(default_factory=list)
    education: list[CandidateEducationIn] = Field(default_factory=list)


class CandidateListResponse(BaseModel):
    model_config = {"from_attributes": True}

    data: list[CandidateOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class CandidateDocumentOut(BaseModel):
    model_config = {"from_attributes": True}

    fld_id: UUID
    fld_candidate_id: UUID
    fld_document_type: str | None
    fld_file_url: str | None
    fld_version: int
    fld_extracted_text: str | None = None
    fld_extracted_fields_json: dict | None = None
    fld_created_at: datetime
    fld_updated_at: datetime

