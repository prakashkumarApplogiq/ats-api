from __future__ import annotations

from pydantic import BaseModel


class ManagerKpi(BaseModel):
    label: str
    value: str
    delta: str
    delta_dir: str  # up/down


class PipelineMetric(BaseModel):
    label: str
    value: int
    delta: str


class TeamStatusRow(BaseModel):
    name: str
    status: str
    active_jobs: int


class RequisitionRow(BaseModel):
    code: str
    role: str
    dept: str
    company: str
    recruiter: str
    status: str
    priority: str
    days_open: int


class ManagerDashboardResponse(BaseModel):
    kpis: list[ManagerKpi]
    pipeline: list[PipelineMetric]
    team: list[TeamStatusRow]
    requisitions: list[RequisitionRow]

