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
    organization_name: str = Field(default="HireQ", max_length=120)
    website: str = Field(default="", max_length=200)
    industry: str = Field(default="", max_length=100)
    company_size: str = Field(default="", max_length=50)
    address: str = Field(default="", max_length=500)
    timezone: str = Field(default="Asia/Kolkata", max_length=80)
    date_format: str = Field(default="DD/MM/YYYY", max_length=40)
    working_days: str = Field(default="Monday - Friday", max_length=100)
    rows_per_page: int = Field(default=10, ge=5, le=100)
    brand_color: str = Field(default="#e07b2a", max_length=50)
    logo_url: str = Field(default="", max_length=500)
    session_timeout_minutes: int = Field(default=30, ge=5, le=1440)
    default_theme: str = Field(default="system", pattern="^(light|dark|system)$")
    smtp_host: str = Field(default="", max_length=200)
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_sender_name: str = Field(default="", max_length=120)
    smtp_sender_email: str = Field(default="", max_length=200)
    smtp_app_password: str = Field(default="", max_length=500)
    smtp_tls_enabled: bool = True
    integrations: list[dict] = Field(default_factory=list)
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
    team_management: list[dict] = Field(default_factory=list)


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
    fld_is_mandatory: bool | None = None
    fld_color: str | None = Field(default=None, max_length=50)


class SmtpTestOut(BaseModel):
    ok: bool
    message: str


class PipelineStageOut(PipelineStageBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_created_at: datetime


class PipelineStageList(BaseModel):
    data: list[PipelineStageOut]
    total: int
