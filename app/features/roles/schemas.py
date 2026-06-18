from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class RoleCreate(BaseModel):
    fld_role_name: str = Field(min_length=1, max_length=50)
    fld_description: str | None = Field(default=None, max_length=200)
    fld_base_role_type: str = Field(default="Recruiter", max_length=50)
    fld_permissions: dict = Field(default_factory=dict)


class RoleUpdate(BaseModel):
    fld_role_name: str | None = Field(default=None, min_length=1, max_length=50)
    fld_description: str | None = Field(default=None, max_length=200)
    fld_base_role_type: str | None = Field(default=None, max_length=50)
    fld_permissions: dict | None = None
    fld_is_active: bool | None = None


class RoleResponse(BaseModel):
    fld_role_id: UUID
    fld_role_name: str
    fld_description: str | None
    fld_base_role_type: str
    fld_permissions: dict
    fld_is_active: bool
    user_count: int
    fld_created_at: datetime


class PaginatedRoleResponse(BaseModel):
    data: list[RoleResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
