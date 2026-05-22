from __future__ import annotations

import math
import secrets
import string
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import asc, desc, func, or_
from sqlalchemy.orm import Session

from app.features.auth.service import hash_password
from app.core.config import settings
from app.features.users.models import City, Department, PasswordHistory, RoleAccess, UserAccount


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _temp_password(length: int = 8) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def total_pages(total: int, page_size: int) -> int:
    return max(1, math.ceil(total / max(1, page_size)))


class UserService:
    def __init__(self, db: Session):
        self.db = db

    def _next_employee_id(self) -> str:
        rows = (
            self.db.query(UserAccount.fld_employee_id)
            .filter(UserAccount.fld_is_deleted.is_(False))
            .all()
        )
        max_num = 0
        for (emp_id,) in rows:
            raw = str(emp_id or "").strip().upper()
            if not raw.startswith("EMP-"):
                continue
            suffix = raw.split("EMP-", 1)[1]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
        return f"EMP-{max_num + 1:04d}"

    def _apply_sort(self, q, sort_by: str, sort_order: str):
        order = (sort_order or "desc").strip().lower()
        direction = desc if order == "desc" else asc

        # Restrict to known sort columns / aliases to avoid accidental no-ops.
        allowed = {
            "fld_employee_id",
            "fld_firstname",
            "fld_lastname",
            "fld_created_at",
            "fld_updated_at",
            "name",
        }
        if sort_by not in allowed:
            sort_by = "fld_created_at"

        # Employee IDs are often numeric-but-stored-as-text. Sorting purely
        # lexicographically gives surprising "10 < 2" behavior, especially in
        # descending. A length+value ordering behaves as users expect for
        # numeric-like strings and is portable across common DBs.
        if sort_by == "fld_employee_id":
            return q.order_by(
                direction(func.length(UserAccount.fld_employee_id)),
                direction(UserAccount.fld_employee_id),
                direction(UserAccount.fld_created_at),
            )

        # Allow a friendly alias for UI sorting.
        if sort_by == "name":
            return q.order_by(
                direction(UserAccount.fld_firstname),
                direction(UserAccount.fld_lastname),
                direction(UserAccount.fld_created_at),
            )

        sort_col = getattr(UserAccount, sort_by, UserAccount.fld_created_at)
        return q.order_by(direction(sort_col), direction(UserAccount.fld_id))

    def get_users(
        self,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: str,
        search: str | None,
        role_id: UUID | None,
        department_id: UUID | None,
        is_active: bool | None,
    ):
        q = (
            self.db.query(UserAccount)
            .join(RoleAccess, UserAccount.fld_role_id == RoleAccess.fld_role_id)
            .join(Department, UserAccount.fld_department_id == Department.fld_department_id)
            .join(City, UserAccount.fld_city_id == City.fld_city_id)
            .filter(UserAccount.fld_is_deleted.is_(False))
        )

        if search:
            s = f"%{(search or '').lower()}%"
            q = q.filter(
                or_(
                    func.lower(func.coalesce(UserAccount.fld_firstname, "")).like(s),
                    func.lower(func.coalesce(UserAccount.fld_lastname, "")).like(s),
                    func.lower(func.coalesce(UserAccount.fld_email, "")).like(s),
                    func.lower(func.coalesce(UserAccount.fld_mobile, "")).like(s),
                )
            )
        if role_id:
            q = q.filter(UserAccount.fld_role_id == role_id)
        if department_id:
            q = q.filter(UserAccount.fld_department_id == department_id)
        if is_active is not None:
            q = q.filter(UserAccount.fld_is_active.is_(is_active))

        q = self._apply_sort(q, sort_by=sort_by, sort_order=sort_order)

        total = q.count()
        rows = q.offset((page - 1) * page_size).limit(page_size).all()
        return rows, total

    def get_team_users(
        self,
        *,
        manager_id: UUID,
        page: int,
        page_size: int,
        sort_by: str,
        sort_order: str,
        search: str | None,
        role_id: UUID | None,
        department_id: UUID | None,
        is_active: bool | None,
    ):
        q = (
            self.db.query(UserAccount)
            .join(RoleAccess, UserAccount.fld_role_id == RoleAccess.fld_role_id)
            .join(Department, UserAccount.fld_department_id == Department.fld_department_id)
            .join(City, UserAccount.fld_city_id == City.fld_city_id)
            .filter(
                UserAccount.fld_is_deleted.is_(False),
                UserAccount.fld_manager_id == manager_id,
            )
        )

        if search:
            s = f"%{(search or '').lower()}%"
            q = q.filter(
                or_(
                    func.lower(func.coalesce(UserAccount.fld_firstname, "")).like(s),
                    func.lower(func.coalesce(UserAccount.fld_lastname, "")).like(s),
                    func.lower(func.coalesce(UserAccount.fld_email, "")).like(s),
                    func.lower(func.coalesce(UserAccount.fld_mobile, "")).like(s),
                )
            )
        if role_id:
            q = q.filter(UserAccount.fld_role_id == role_id)
        if department_id:
            q = q.filter(UserAccount.fld_department_id == department_id)
        if is_active is not None:
            q = q.filter(UserAccount.fld_is_active.is_(is_active))

        q = self._apply_sort(q, sort_by=sort_by, sort_order=sort_order)

        total = q.count()
        rows = q.offset((page - 1) * page_size).limit(page_size).all()
        return rows, total

    def create_user(self, data: dict, avatar_url: str | None) -> UserAccount:
        data = dict(data)
        employee_id = (data.get("fld_employee_id") or "").strip()
        if not employee_id:
            employee_id = self._next_employee_id()
        data["fld_employee_id"] = employee_id

        if (
            self.db.query(UserAccount)
            .filter(UserAccount.fld_email == data["fld_email"], UserAccount.fld_is_deleted.is_(False))
            .first()
        ):
            raise ValueError("Email already exists")
        if (
            self.db.query(UserAccount)
            .filter(
                UserAccount.fld_employee_id == data["fld_employee_id"],
                UserAccount.fld_is_deleted.is_(False),
            )
            .first()
        ):
            raise ValueError("Employee ID already exists")

        now = _utcnow()
        pwd = (data.pop("fld_password", None) or "").strip() or _temp_password()
        if len(pwd) < settings.password_min_length:
            raise ValueError(f"Password must be at least {settings.password_min_length} characters")
        is_active = bool(data.pop("fld_is_active", True))
        user = UserAccount(
            **data,
            fld_password_hash=hash_password(pwd),
            fld_profile_picture=avatar_url,
            fld_is_active=is_active,
            fld_is_deleted=False,
            fld_failed_login_attempts=0,
            fld_lockout_until=None,
            fld_last_login_at=None,
            fld_created_at=now,
            fld_updated_at=now,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def set_password(self, user: UserAccount, new_password: str) -> None:
        pwd = (new_password or "").strip()
        if len(pwd) < settings.password_min_length:
            raise ValueError(f"Password must be at least {settings.password_min_length} characters")
        now = _utcnow()
        # store history (best-effort)
        try:
            self.db.add(
                PasswordHistory(
                    fld_userid=user.fld_id,
                    fld_old_password_hash=user.fld_password_hash,
                    fld_changed_at=now,
                    fld_is_active=True,
                    fld_is_deleted=False,
                    fld_created_at=now,
                    fld_updated_at=now,
                )
            )
        except Exception:
            pass
        user.fld_password_hash = hash_password(pwd)
        user.fld_failed_login_attempts = 0
        user.fld_lockout_until = None
        user.fld_updated_at = now
        self.db.commit()

    def get_user(self, user_id: UUID) -> UserAccount | None:
        return (
            self.db.query(UserAccount)
            .filter(UserAccount.fld_id == user_id, UserAccount.fld_is_deleted.is_(False))
            .first()
        )

    def update_user(self, user: UserAccount, patch: dict, avatar_url: str | None) -> UserAccount:
        if "fld_password" in patch and patch["fld_password"]:
            self.set_password(user, str(patch["fld_password"]))
            patch = dict(patch)
            patch.pop("fld_password", None)
        if "fld_email" in patch and patch["fld_email"]:
            existing = (
                self.db.query(UserAccount)
                .filter(
                    UserAccount.fld_email == patch["fld_email"],
                    UserAccount.fld_id != user.fld_id,
                    UserAccount.fld_is_deleted.is_(False),
                )
                .first()
            )
            if existing:
                raise ValueError("Email already exists")
        if "fld_employee_id" in patch and patch["fld_employee_id"]:
            existing = (
                self.db.query(UserAccount)
                .filter(
                    UserAccount.fld_employee_id == patch["fld_employee_id"],
                    UserAccount.fld_id != user.fld_id,
                    UserAccount.fld_is_deleted.is_(False),
                )
                .first()
            )
            if existing:
                raise ValueError("Employee ID already exists")

        for k, v in patch.items():
            if v is None:
                continue
            setattr(user, k, v)
        if avatar_url is not None:
            user.fld_profile_picture = avatar_url
        user.fld_updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(user)
        return user

    def soft_delete_user(self, user: UserAccount) -> None:
        user.fld_is_deleted = True
        user.fld_is_active = False
        user.fld_updated_at = _utcnow()
        self.db.commit()

    def toggle_status(self, user: UserAccount) -> UserAccount:
        user.fld_is_active = not user.fld_is_active
        user.fld_updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(user)
        return user
