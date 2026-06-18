from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class TokenPair(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MeResponse(BaseModel):
    fld_id: UUID
    fld_employee_id: str
    # Response must be resilient to legacy/bad data; validate on input instead.
    fld_email: str
    fld_firstname: str
    fld_lastname: str
    fld_mobile: str
    fld_address: str | None
    fld_profile_picture: str | None
    fld_is_active: bool
    fld_role_id: UUID
    role_name: str
    fld_base_role_type: str | None = None
    fld_permissions: dict | None = None
    fld_department_id: UUID
    department_name: str
    fld_city_id: UUID
    city_name: str
    fld_last_login_at: datetime | None
    fld_created_at: datetime


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1)
    new_password: str = Field(min_length=1)
    confirm_password: str = Field(min_length=1)

    @model_validator(mode="after")
    def _passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self

    @field_validator("new_password")
    @classmethod
    def _validate_strength(cls, v: str):
        # min 8, 1 upper, 1 lower, 1 number, 1 special
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not any(c.islower() for c in v):
            raise ValueError("Password must include a lowercase letter")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must include an uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must include a number")
        if not any(not c.isalnum() for c in v):
            raise ValueError("Password must include a special character")
        return v


class SessionResponse(BaseModel):
    id: UUID
    device: str
    browser: str
    location: str
    time_desc: str
    is_current: bool

