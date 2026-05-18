from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Literal


class ProfileUpdate(BaseModel):
    fld_firstname: str | None = Field(default=None, min_length=1, max_length=50)
    fld_lastname: str | None = Field(default=None, min_length=1, max_length=50)
    fld_email: str | None = None
    fld_mobile: str | None = Field(default=None, pattern=r"^[+]?[0-9]{10,15}$")
    fld_address: str | None = Field(default=None, max_length=200)
    fld_city_id: UUID | None = None
    fld_role_id: UUID | None = None
    fld_department_id: UUID | None = None


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=1)
    confirm_password: str = Field(min_length=1)

    @model_validator(mode="after")
    def _match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self

    @field_validator("new_password")
    @classmethod
    def _validate_strength(cls, v: str):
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


class SessionInfo(BaseModel):
    fld_login_id: UUID
    fld_login_time: datetime
    fld_ip_address: str
    fld_device_info: str | None
    fld_last_login_at: datetime | None


ThemeMode = Literal["light", "dark", "system"]


class UserPreferenceOut(BaseModel):
    theme: ThemeMode = "system"


class UserPreferenceUpdate(BaseModel):
    theme: ThemeMode
