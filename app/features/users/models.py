from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    SmallInteger,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql.sqltypes import Uuid

from app.shared.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Country(Base):
    __tablename__ = "tbl_countries"

    fld_country_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_country_name: Mapped[str] = mapped_column(String(80), nullable=False)
    fld_country_code: Mapped[str | None] = mapped_column(String(10), nullable=True)

    fld_is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fld_is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    states: Mapped[list["State"]] = relationship("State", back_populates="country")


class State(Base):
    __tablename__ = "tbl_states"

    fld_state_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_country_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tbl_countries.fld_country_id"), nullable=False, index=True
    )
    fld_state_name: Mapped[str] = mapped_column(String(80), nullable=False)
    fld_state_code: Mapped[str | None] = mapped_column(String(20), nullable=True)

    fld_is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fld_is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    country: Mapped[Country] = relationship("Country", back_populates="states")
    cities: Mapped[list["City"]] = relationship("City", back_populates="state")


class City(Base):
    __tablename__ = "tbl_cities"

    fld_city_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_city_name: Mapped[str] = mapped_column(String(50), nullable=False)
    fld_state_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("tbl_states.fld_state_id"), nullable=True, index=True
    )
    fld_state: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fld_country: Mapped[str | None] = mapped_column(String(50), nullable=True)

    fld_is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fld_is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    state: Mapped[State | None] = relationship("State", back_populates="cities")


class Department(Base):
    __tablename__ = "tbl_departments"

    fld_department_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_department_name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)

    fld_is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fld_is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class RoleAccess(Base):
    __tablename__ = "tbl_roles_access"

    fld_role_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_role_name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    fld_description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fld_base_role_type: Mapped[str] = mapped_column(String(50), nullable=False, default="Recruiter")
    fld_permissions: Mapped[dict[str, any]] = mapped_column(JSON, nullable=False, default=dict)

    fld_is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fld_is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class UserAccount(Base):
    __tablename__ = "tbl_users"

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_employee_id: Mapped[str] = mapped_column(String(50), nullable=False)
    fld_email: Mapped[str] = mapped_column(String(255), nullable=False)
    fld_password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    fld_password_hint: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fld_profile_picture: Mapped[str | None] = mapped_column(String(500), nullable=True)
    fld_firstname: Mapped[str] = mapped_column(String(50), nullable=False)
    fld_lastname: Mapped[str] = mapped_column(String(50), nullable=False)

    fld_role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tbl_roles_access.fld_role_id"), nullable=False
    )
    fld_department_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tbl_departments.fld_department_id"), nullable=False
    )
    fld_mobile: Mapped[str] = mapped_column(String(20), nullable=False)
    fld_address: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fld_city_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_cities.fld_city_id"), nullable=False)

    fld_manager_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("tbl_users.fld_id", ondelete="SET NULL"), nullable=True
    )

    fld_permission_overrides: Mapped[dict[str, any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    fld_job_access_overrides: Mapped[dict[str, any]] = mapped_column(
        JSON, nullable=False, default=dict
    )

    @property
    def merged_permissions(self) -> dict:
        import copy
        role_perms = self.role.fld_permissions if self.role else {}
        merged = copy.deepcopy(role_perms or {})
        if "resources" not in merged:
            merged["resources"] = {}
            
        for res_name, level in (self.fld_permission_overrides or {}).items():
            if level == "none":
                merged["resources"][res_name] = {
                    "read": False,
                    "write": False,
                    "create": False,
                    "delete": False,
                    "admin": False,
                }
            elif level == "read":
                merged["resources"][res_name] = {
                    "read": True,
                    "write": False,
                    "create": False,
                    "delete": False,
                    "admin": False,
                }
            elif level == "write":
                merged["resources"][res_name] = {
                    "read": True,
                    "write": True,
                    "create": True,
                    "delete": False,
                    "admin": False,
                }
            elif level == "admin":
                merged["resources"][res_name] = {
                    "read": True,
                    "write": True,
                    "create": True,
                    "delete": True,
                    "admin": True,
                }
        return merged

    fld_is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fld_failed_login_attempts: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)
    fld_lockout_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fld_is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fld_last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    role: Mapped[RoleAccess] = relationship("RoleAccess")
    department: Mapped[Department] = relationship("Department")
    city: Mapped[City] = relationship("City")


class UserPreference(Base):
    __tablename__ = "tbl_user_preferences"
    __table_args__ = (UniqueConstraint("fld_userid", name="uq_tbl_user_preferences_userid"),)

    fld_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_userid: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tbl_users.fld_id", ondelete="CASCADE"), nullable=False, index=True
    )
    fld_theme: Mapped[str] = mapped_column(String(20), nullable=False, default="system")
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped[UserAccount] = relationship("UserAccount")


class UserLoginHistory(Base):
    __tablename__ = "tbl_users_login_history"

    fld_login_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_userid: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_users.fld_id"), nullable=False)
    fld_login_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    fld_ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    fld_user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    fld_device_info: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fld_refresh_token: Mapped[str | None] = mapped_column(String(500), nullable=True)
    fld_is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fld_is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fld_last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped[UserAccount] = relationship("UserAccount")


class PasswordHistory(Base):
    __tablename__ = "tbl_password_history"

    fld_history_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_userid: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_users.fld_id"), nullable=False)
    fld_old_password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    fld_changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    fld_is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fld_is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    fld_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped[UserAccount] = relationship("UserAccount")


class PasswordResetOTP(Base):
    """
    Not part of the PDF's 6-table list, but required for forgot/reset password flow.
    Kept in the same subsystem for now.
    """

    __tablename__ = "tbl_password_reset_otps"

    fld_otp_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    fld_userid: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tbl_users.fld_id"), nullable=False)
    fld_otp_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    fld_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    fld_is_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fld_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped[UserAccount] = relationship("UserAccount")
