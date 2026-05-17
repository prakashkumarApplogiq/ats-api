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


class AdminRecruitmentKpis(BaseModel):
    total_applications: int
    active_job_pipelines: int
    avg_time_to_hire_days: float
    conversion_ratio: float


class CountRow(BaseModel):
    label: str
    count: int


class RecruiterWorkloadRow(BaseModel):
    recruiter_id: str
    recruiter_name: str
    applications: int
    active_jobs: int
    interviews: int
    offers: int
    hires: int


class ConversionFunnelRow(BaseModel):
    stage: str
    count: int
    ratio: float


class TimeToHireTrendRow(BaseModel):
    period: str
    avg_days: float


class AdminRecruitmentDashboardResponse(BaseModel):
    kpis: AdminRecruitmentKpis
    stage_distribution: list[CountRow]
    recruiter_workload: list[RecruiterWorkloadRow]
    position_status: list[CountRow]
    conversion_funnel: list[ConversionFunnelRow]
    time_to_hire_trend: list[TimeToHireTrendRow]

