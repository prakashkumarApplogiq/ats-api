from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    fld_firstname: str = Field(min_length=1, max_length=50)
    fld_lastname: str = Field(min_length=1, max_length=50)
    fld_employee_id: str = Field(min_length=1, max_length=50)
    fld_email: EmailStr
    fld_role_id: UUID
    fld_department_id: UUID
    fld_mobile: str = Field(pattern=r"^[+]?[0-9]{10,15}$")
    fld_city_id: UUID
    fld_address: str | None = Field(default=None, max_length=200)


class UserUpdate(BaseModel):
    fld_firstname: str | None = Field(default=None, min_length=1, max_length=50)
    fld_lastname: str | None = Field(default=None, min_length=1, max_length=50)
    fld_employee_id: str | None = Field(default=None, min_length=1, max_length=50)
    fld_email: EmailStr | None = None
    fld_role_id: UUID | None = None
    fld_department_id: UUID | None = None
    fld_mobile: str | None = Field(default=None, pattern=r"^[+]?[0-9]{10,15}$")
    fld_city_id: UUID | None = None
    fld_address: str | None = Field(default=None, max_length=200)
    fld_is_active: bool | None = None


class UserResponse(BaseModel):
    fld_id: UUID
    fld_employee_id: str
    # Response must be resilient to legacy/bad data; validate on input instead.
    fld_email: str
    fld_firstname: str
    fld_lastname: str
    fld_role_id: UUID
    role_name: str
    fld_department_id: UUID
    department_name: str
    fld_mobile: str
    fld_city_id: UUID
    city_name: str
    fld_address: str | None
    fld_is_active: bool
    fld_last_login_at: datetime | None
    fld_created_at: datetime
    fld_updated_at: datetime
    fld_profile_picture: str | None
    fld_manager_id: UUID | None = None
    manager_name: str | None = None


class PaginatedUserResponse(BaseModel):
    data: list[UserResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class MyTeamUserUpdate(BaseModel):
    fld_firstname: str | None = Field(default=None, min_length=1, max_length=50)
    fld_lastname: str | None = Field(default=None, min_length=1, max_length=50)
    fld_mobile: str | None = Field(default=None, pattern=r"^[+]?[0-9]{10,15}$")
    fld_city_id: UUID | None = None
    fld_address: str | None = Field(default=None, max_length=200)
    fld_is_active: bool | None = None


class JobAccessItem(BaseModel):
    job_id: str
    job_title: str
    can_access: bool


class MyTeamPermissionsResponse(BaseModel):
    user_id: UUID
    role_id: UUID
    role_name: str
    permissions: dict[str, str]
    job_access: list[JobAccessItem]


class UpdatePermissionsBody(BaseModel):
    permissions: dict[str, str]


class JobAccessUpdateItem(BaseModel):
    job_id: str
    can_access: bool


class UpdateJobAccessBody(BaseModel):
    job_access: list[JobAccessUpdateItem]


