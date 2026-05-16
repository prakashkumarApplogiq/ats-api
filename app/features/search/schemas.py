from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.features.candidates.schemas import CandidateOut


class MatchRequest(BaseModel):
    job_id: str


class MatchResult(BaseModel):
    candidate: CandidateOut
    score: float
    highlights: list[str] = []


class MatchResponse(BaseModel):
    job_id: str
    items: list[MatchResult]


# --- Unified candidate search ---


class SearchFilters(BaseModel):
    experience_min: float | None = Field(default=None, ge=0, le=80)
    experience_max: float | None = Field(default=None, ge=0, le=80)
    location: str | None = Field(default=None, max_length=150)
    notice_period_max: int | None = Field(default=None, ge=0, le=3650)
    current_company: str | None = Field(default=None, max_length=150)
    status: str | None = Field(default=None, max_length=50)
    skills_all: list[str] = Field(default_factory=list)
    skills_or: list[str] = Field(default_factory=list)
    expected_ctc_min: float | None = Field(default=None, ge=0)
    expected_ctc_max: float | None = Field(default=None, ge=0)
    created_from: date | None = None
    created_to: date | None = None


class BooleanSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    filters: SearchFilters = Field(default_factory=SearchFilters)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class BooleanSearchResponse(BaseModel):
    items: list[CandidateOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class CandidateSearchRequest(BaseModel):
    query: str | None = Field(default=None, max_length=2000)
    mode: Literal["keyword", "ai", "hybrid"] = "keyword"
    filters: SearchFilters = Field(default_factory=SearchFilters)
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class ScoreBreakdown(BaseModel):
    skill: float = 0.0
    experience: float = 0.0
    location: float = 0.0
    recency: float = 0.0
    keyword: float = 0.0
    ai: float = 0.0


class SearchHighlights(BaseModel):
    designation: str | None = None
    company: str | None = None
    resume_excerpt: str | None = None


class CandidateSearchHit(BaseModel):
    candidate: CandidateOut
    match_score: float = Field(ge=0, le=100)
    score_breakdown: ScoreBreakdown
    matched_skills: list[str] = Field(default_factory=list)
    highlights: SearchHighlights = Field(default_factory=SearchHighlights)


class CandidateSearchResponse(BaseModel):
    items: list[CandidateSearchHit]
    total: int
    page: int
    page_size: int
    total_pages: int


class SavedSearchCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    query_json: dict = Field(default_factory=dict)


class SavedSearchOut(BaseModel):
    fld_id: str
    fld_name: str
    fld_query_json: dict
    fld_last_used_at: str | None = None
    fld_created_at: str
    fld_updated_at: str


class TalentPoolCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)


class TalentPoolOut(BaseModel):
    fld_id: str
    fld_name: str
    fld_description: str | None = None
    fld_created_at: str
    fld_updated_at: str
    member_count: int = 0


class TalentPoolMembersAdd(BaseModel):
    candidate_ids: list[str] = Field(min_length=1, max_length=500)
