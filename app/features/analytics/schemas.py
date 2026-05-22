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
    total_open_jobs: int
    active_candidates: int
    interviews_scheduled: int
    offers_released: int
    successful_hires: int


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
    hiring_pipeline_overview: list[CountRow]
    recruiter_performance_summary: list[RecruiterWorkloadRow]
    position_status: list[CountRow]
    time_to_hire_trend: list[TimeToHireTrendRow]


class RecruiterActivityRow(BaseModel):
    recruiter_id: str
    recruiter_name: str
    candidates: int
    submissions: int
    offers: int


class SourcingTrendRow(BaseModel):
    period: str
    count: int


class HrTeamAnalyticsResponse(BaseModel):
    stage_distribution: list[CountRow]
    recruiter_activity: list[RecruiterActivityRow]
    position_status: list[CountRow]
    sourcing_trends: list[SourcingTrendRow]
    pipeline_progression: list[CountRow] = []
