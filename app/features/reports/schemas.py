from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ReportColumn(BaseModel):
    key: str
    label: str


class ReportResponse(BaseModel):
    report_type: str
    title: str
    columns: list[ReportColumn]
    rows: list[dict[str, Any]]
    summary: dict[str, Any] = {}
