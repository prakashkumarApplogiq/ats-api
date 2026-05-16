from __future__ import annotations

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class OnboardingOut(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    candidate_name: str
    role: str
    company: str
    joining_date: date | None
    progress_percent: int
    status: str
    hr_owner: str
    checklist_state: list[dict] = Field(default_factory=list)
    created_at: datetime


class OnboardingCreate(BaseModel):
    candidate_name: str
    role: str = ""
    company: str = ""
    joining_date: Optional[date] = None
    progress_percent: int = 0
    status: str = "Pending"
    hr_owner: str = ""


class OnboardingUpdate(BaseModel):
    candidate_name: Optional[str] = None
    role: Optional[str] = None
    company: Optional[str] = None
    joining_date: Optional[date] = None
    progress_percent: Optional[int] = None
    status: Optional[str] = None
    hr_owner: Optional[str] = None


class OffboardingOut(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    employee_name: str
    role: str
    company: str
    exit_date: date | None
    reason: str
    progress_percent: int
    status: str
    rehire_eligible: str
    checklist_state: list[dict] = Field(default_factory=list)
    created_at: datetime


class OffboardingCreate(BaseModel):
    employee_name: str
    role: str = ""
    company: str = ""
    exit_date: Optional[date] = None
    reason: str = ""
    progress_percent: int = 0
    status: str = "Pending"
    rehire_eligible: str = "No"


class OffboardingUpdate(BaseModel):
    employee_name: Optional[str] = None
    role: Optional[str] = None
    company: Optional[str] = None
    exit_date: Optional[date] = None
    reason: Optional[str] = None
    progress_percent: Optional[int] = None
    status: Optional[str] = None
    rehire_eligible: Optional[str] = None


class OnboardingList(BaseModel):
    items: list[OnboardingOut]
    total: int


class OffboardingList(BaseModel):
    items: list[OffboardingOut]
    total: int


class ChecklistUpdateItem(BaseModel):
    key: str
    label: str
    completed: bool = False


class ChecklistUpdateBody(BaseModel):
    checklist_state: list[ChecklistUpdateItem]

