from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from jose import jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.core.config import settings
from app.features.users.models import (
    City,
    Department,
    PasswordHistory,
    PasswordResetOTP,
    RoleAccess,
    UserAccount,
    UserLoginHistory,
)


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_aware_utc(dt: datetime) -> datetime:
    # SQLite can return naive datetimes even when timezone=True
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def create_access_token(user: UserAccount) -> str:
    exp = _now() + timedelta(minutes=settings.access_token_minutes)
    role_name = user.role.fld_role_name if user.role else ""
    permissions = user.merged_permissions
    payload = {
        "sub": str(user.fld_id),
        "role": role_name,
        "permissions": permissions,
        "iat": int(_now().timestamp()),
        "exp": exp,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_otp() -> str:
    # 6-digit OTP
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(otp: str) -> str:
    return hashlib.sha256(otp.encode("utf-8")).hexdigest()


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def _next_employee_seq(self) -> int:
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
        return max_num + 1

    def _next_employee_id(self) -> str:
        return f"EMP-{self._next_employee_seq():04d}"

    def ensure_seed_users(self) -> None:
        # Ensure demo users exist in the new tbl_users schema for local dev.
        admin_role = (
            self.db.query(RoleAccess)
            .filter(RoleAccess.fld_role_name == "Admin", RoleAccess.fld_is_deleted.is_(False))
            .first()
        )
        recruiter_role = (
            self.db.query(RoleAccess)
            .filter(RoleAccess.fld_role_name == "Recruiter", RoleAccess.fld_is_deleted.is_(False))
            .first()
        )
        manager_role = (
            self.db.query(RoleAccess)
            .filter(RoleAccess.fld_role_name == "Manager", RoleAccess.fld_is_deleted.is_(False))
            .first()
        )
        dept = (
            self.db.query(Department)
            .filter(Department.fld_department_name == "Management", Department.fld_is_deleted.is_(False))
            .first()
        )
        city = self.db.query(City).filter(City.fld_is_deleted.is_(False)).first()
        if not admin_role or not recruiter_role or not manager_role or not dept or not city:
            # Seed migration should have inserted these, but if not, skip seeding.
            return

        next_emp_seq = self._next_employee_seq()

        avatars = [
            "/uploads/profile-picture/avatar-01.svg",
            "/uploads/profile-picture/avatar-02.svg",
            "/uploads/profile-picture/avatar-03.svg",
            "/uploads/profile-picture/avatar-04.svg",
            "/uploads/profile-picture/avatar-05.svg",
        ]

        demo = [
            ("admin@hireq.com", "System", "Administrator", admin_role),
            ("recruiter@ats.com", "Senior", "Recruiter", recruiter_role),
            ("manager@ats.com", "HR", "Manager", manager_role),
        ]
        now = _now()
        for idx, (email, fn, ln, role) in enumerate(demo, start=1):
            existing = (
                self.db.query(UserAccount)
                .filter(UserAccount.fld_email == email, UserAccount.fld_is_deleted.is_(False))
                .first()
            )
            if existing:
                # keep demo accounts usable across test runs
                existing.fld_firstname = fn
                existing.fld_lastname = ln
                existing.fld_role_id = role.fld_role_id
                existing.fld_department_id = dept.fld_department_id
                existing.fld_city_id = city.fld_city_id
                existing.fld_mobile = existing.fld_mobile or "+910000000000"
                existing.fld_is_active = True
                existing.fld_password_hash = hash_password("admin@123")
                existing.fld_profile_picture = existing.fld_profile_picture or avatars[(idx - 1) % len(avatars)]
                existing.fld_failed_login_attempts = 0
                existing.fld_lockout_until = None
                existing.fld_updated_at = now
            else:
                self.db.add(
                    UserAccount(
                        fld_employee_id=f"EMP-{next_emp_seq:04d}",
                        fld_email=email,
                        fld_password_hash=hash_password("admin@123"),
                        fld_firstname=fn,
                        fld_lastname=ln,
                        fld_role_id=role.fld_role_id,
                        fld_department_id=dept.fld_department_id,
                        fld_mobile="+910000000000",
                        fld_city_id=city.fld_city_id,
                        fld_profile_picture=avatars[(idx - 1) % len(avatars)],
                        fld_is_active=True,
                        fld_is_deleted=False,
                        fld_created_at=now,
                        fld_updated_at=now,
                    )
                )
                next_emp_seq += 1
        self.db.commit()

        # Add more mock users for realistic admin screens.
        # This is idempotent: users are keyed by email.
        extra_names = [
            ("Ava", "Thompson"),
            ("Marcus", "Lee"),
            ("Priya", "Sharma"),
            ("James", "OBrien"),
            ("Sofia", "Mendez"),
            ("Noah", "Patel"),
            ("Mia", "Khan"),
            ("Ethan", "Gupta"),
            ("Isabella", "Fernandez"),
            ("Liam", "Wong"),
            ("Olivia", "Singh"),
            ("Arjun", "Nair"),
        ]

        roles = [admin_role, recruiter_role, manager_role]
        depts = (
            self.db.query(Department)
            .filter(Department.fld_is_deleted.is_(False), Department.fld_is_active.is_(True))
            .all()
        ) or [dept]
        cities = (
            self.db.query(City)
            .filter(City.fld_is_deleted.is_(False), City.fld_is_active.is_(True))
            .all()
        ) or [city]

        for idx, (fn, ln) in enumerate(extra_names, start=10):
            email = f"{fn.lower()}.{ln.lower()}@example.com"
            existing = (
                self.db.query(UserAccount)
                .filter(UserAccount.fld_email == email, UserAccount.fld_is_deleted.is_(False))
                .first()
            )
            if existing:
                if not existing.fld_profile_picture:
                    existing.fld_profile_picture = avatars[idx % len(avatars)]
                continue
            r = roles[idx % len(roles)]
            d = depts[idx % len(depts)]
            c = cities[idx % len(cities)]
            self.db.add(
                UserAccount(
                    fld_employee_id=f"EMP-{next_emp_seq:04d}",
                    fld_email=email,
                    fld_password_hash=hash_password("admin@123"),
                    fld_firstname=fn,
                    fld_lastname=ln,
                    fld_role_id=r.fld_role_id,
                    fld_department_id=d.fld_department_id,
                    fld_mobile=f"+91{9000000000 + idx:010d}"[:13],
                    fld_city_id=c.fld_city_id,
                    fld_address=None,
                    fld_profile_picture=avatars[idx % len(avatars)],
                    fld_is_active=True,
                    fld_is_deleted=False,
                    fld_failed_login_attempts=0,
                    fld_lockout_until=None,
                    fld_last_login_at=None,
                    fld_created_at=_now(),
                    fld_updated_at=_now(),
                )
            )
            next_emp_seq += 1
        self.db.commit()

    def get_user_by_email(self, email: str) -> UserAccount | None:
        return (
            self.db.query(UserAccount)
            .filter(
                UserAccount.fld_email == email,
                UserAccount.fld_is_deleted.is_(False),
            )
            .first()
        )

    def authenticate(self, email: str, password: str) -> UserAccount | None:
        user = self.get_user_by_email(email)
        if not user:
            return None
        if not user.fld_is_active:
            return None
        if user.fld_lockout_until and _as_aware_utc(user.fld_lockout_until) > _now():
            return None

        if not verify_password(password, user.fld_password_hash):
            user.fld_failed_login_attempts += 1
            if user.fld_failed_login_attempts >= settings.lockout_max_attempts:
                user.fld_lockout_until = _now() + timedelta(minutes=settings.lockout_minutes)
                # keep attempts at max to allow UI messaging; reset on success
            self.db.commit()
            return None

        user.fld_failed_login_attempts = 0
        user.fld_lockout_until = None
        user.fld_last_login_at = _now()
        self.db.commit()
        return user

    def start_session(
        self,
        user: UserAccount,
        ip_address: str,
        user_agent: str | None,
        device_info: str | None,
    ) -> tuple[str, str]:
        # Deactivate any duplicate active sessions for this user on the same system/browser
        if user_agent:
            self.db.query(UserLoginHistory).filter(
                UserLoginHistory.fld_userid == user.fld_id,
                UserLoginHistory.fld_ip_address == ip_address,
                UserLoginHistory.fld_user_agent == user_agent,
                UserLoginHistory.fld_is_active == True,
            ).update({UserLoginHistory.fld_is_active: False}, synchronize_session=False)

        refresh = generate_refresh_token()
        refresh_hash = hash_refresh_token(refresh)
        now = _now()
        row = UserLoginHistory(
            fld_userid=user.fld_id,
            fld_login_time=now,
            fld_ip_address=ip_address,
            fld_user_agent=user_agent,
            fld_device_info=device_info,
            fld_refresh_token=refresh_hash,
            fld_is_active=True,
            fld_is_deleted=False,
            fld_last_login_at=now,
            fld_created_at=now,
            fld_updated_at=now,
        )
        self.db.add(row)
        self.db.commit()
        access = create_access_token(user)
        return access, refresh

    def rotate_refresh(self, refresh_token: str) -> tuple[UserAccount, str, str]:
        token_hash = hash_refresh_token(refresh_token)
        sess = (
            self.db.query(UserLoginHistory)
            .filter(
                UserLoginHistory.fld_refresh_token == token_hash,
                UserLoginHistory.fld_is_active.is_(True),
                UserLoginHistory.fld_is_deleted.is_(False),
            )
            .first()
        )
        if not sess:
            raise ValueError("Session expired")
        user = (
            self.db.query(UserAccount)
            .filter(
                UserAccount.fld_id == sess.fld_userid,
                UserAccount.fld_is_active.is_(True),
                UserAccount.fld_is_deleted.is_(False),
            )
            .first()
        )
        if not user:
            raise ValueError("Session expired")

        new_refresh = generate_refresh_token()
        sess.fld_refresh_token = hash_refresh_token(new_refresh)
        sess.fld_last_login_at = _now()
        self.db.commit()
        return user, create_access_token(user), new_refresh

    def logout(self, user_id) -> None:
        sess = (
            self.db.query(UserLoginHistory)
            .filter(
                UserLoginHistory.fld_userid == user_id,
                UserLoginHistory.fld_is_active.is_(True),
                UserLoginHistory.fld_is_deleted.is_(False),
            )
            .order_by(UserLoginHistory.fld_login_time.desc())
            .first()
        )
        if sess:
            sess.fld_is_active = False
            self.db.commit()

    def create_password_reset_otp(self, user: UserAccount) -> str:
        otp = generate_otp()
        now = _now()
        row = PasswordResetOTP(
            fld_userid=user.fld_id,
            fld_otp_hash=hash_otp(otp),
            fld_expires_at=now + timedelta(minutes=30),
            fld_is_used=False,
            fld_created_at=now,
        )
        self.db.add(row)
        self.db.commit()
        return otp

    def reset_password_with_otp(self, otp: str, new_password: str) -> None:
        now = _now()
        otp_row = (
            self.db.query(PasswordResetOTP)
            .filter(
                PasswordResetOTP.fld_otp_hash == hash_otp(otp),
                PasswordResetOTP.fld_is_used.is_(False),
                PasswordResetOTP.fld_expires_at > now,
            )
            .order_by(PasswordResetOTP.fld_created_at.desc())
            .first()
        )
        if not otp_row:
            raise ValueError("Invalid or expired token")
        user = (
            self.db.query(UserAccount)
            .filter(
                UserAccount.fld_id == otp_row.fld_userid,
                UserAccount.fld_is_deleted.is_(False),
            )
            .first()
        )
        if not user:
            raise ValueError("Invalid or expired token")

        # check last 5 password history hashes + current
        recent = (
            self.db.query(PasswordHistory)
            .filter(
                PasswordHistory.fld_userid == user.fld_id,
                PasswordHistory.fld_is_deleted.is_(False),
            )
            .order_by(PasswordHistory.fld_changed_at.desc())
            .limit(5)
            .all()
        )
        if verify_password(new_password, user.fld_password_hash):
            raise ValueError("Password recently used")
        for h in recent:
            if verify_password(new_password, h.fld_old_password_hash):
                raise ValueError("Password recently used")

        # write history and update password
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
        user.fld_password_hash = hash_password(new_password)
        otp_row.fld_is_used = True
        self.db.commit()

