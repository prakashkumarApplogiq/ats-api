from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


# ── System Settings (key/value) ──────────────────────────────────────────────

class SettingOut(BaseModel):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_key: str
    fld_value: str | None
    fld_description: str | None
    fld_updated_at: datetime


class SettingsConfig(BaseModel):
    """Flat view of all editable config values for the frontend."""
    company_id_prefix: str = Field(default="CL", max_length=20)
    company_id_digits: int = Field(default=3, ge=1, le=10)
    job_id_prefix: str = Field(default="JB", max_length=20)
    job_id_digits: int = Field(default=4, ge=1, le=10)
    candidate_id_prefix: str = Field(default="CA", max_length=20)
    candidate_id_digits: int = Field(default=4, ge=1, le=10)
    requisition_id_prefix: str = Field(default="RQ", max_length=20)
    requisition_id_digits: int = Field(default=4, ge=1, le=10)
    onboarding_checklist_template: list[str] = Field(default_factory=list)
    offboarding_checklist_template: list[str] = Field(default_factory=list)


# ── Global Pipeline Stages ───────────────────────────────────────────────────

class PipelineStageBase(BaseModel):
    fld_stage_name: str = Field(..., max_length=100)
    fld_stage_order: int = 0
    fld_is_mandatory: bool = False
    fld_color: str | None = Field(default=None, max_length=50)


class PipelineStageCreate(PipelineStageBase):
    pass


class PipelineStageUpdate(BaseModel):
    fld_stage_name: str | None = Field(default=None, max_length=100)
    fld_stage_order: int | None = None
    fld_color: str | None = Field(default=None, max_length=50)


class PipelineStageOut(PipelineStageBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_created_at: datetime


class PipelineStageList(BaseModel):
    data: list[PipelineStageOut]
    total: int
