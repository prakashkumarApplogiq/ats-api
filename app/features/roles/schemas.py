from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


PermissionLevel = str  # 'Full'|'Limited'|'View'|'None'


class RoleCreate(BaseModel):
    fld_role_name: str = Field(min_length=1, max_length=50)
    fld_description: str | None = Field(default=None, max_length=200)
    fld_permissions: dict[str, PermissionLevel]

    @field_validator("fld_permissions")
    @classmethod
    def _validate_permissions(cls, v: dict[str, str]):
        allowed = {"Full", "Limited", "View", "None"}
        for k, val in v.items():
            if val not in allowed:
                raise ValueError(f"Invalid permission '{val}' for '{k}'")
        return v


class RoleUpdate(BaseModel):
    fld_role_name: str | None = Field(default=None, min_length=1, max_length=50)
    fld_description: str | None = Field(default=None, max_length=200)
    fld_permissions: dict[str, PermissionLevel] | None = None
    fld_is_active: bool | None = None

    @field_validator("fld_permissions")
    @classmethod
    def _validate_permissions(cls, v: dict[str, str] | None):
        if v is None:
            return v
        allowed = {"Full", "Limited", "View", "None"}
        for k, val in v.items():
            if val not in allowed:
                raise ValueError(f"Invalid permission '{val}' for '{k}'")
        return v


class RoleResponse(BaseModel):
    fld_role_id: UUID
    fld_role_name: str
    fld_description: str | None
    fld_permissions: dict[str, PermissionLevel]
    fld_is_active: bool
    user_count: int
    fld_created_at: datetime


class PaginatedRoleResponse(BaseModel):
    data: list[RoleResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

