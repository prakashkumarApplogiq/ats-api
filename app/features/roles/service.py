from __future__ import annotations

import math
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.users.models import RoleAccess, UserAccount


class RoleService:
    def __init__(self, db: Session):
        self.db = db

    def get_roles(self, page: int, page_size: int) -> tuple[list[tuple[RoleAccess, int]], int]:
        q = (
            self.db.query(
                RoleAccess,
                func.count(UserAccount.fld_id).label("user_count"),
            )
            .outerjoin(
                UserAccount,
                (UserAccount.fld_role_id == RoleAccess.fld_role_id)
                & (UserAccount.fld_is_deleted.is_(False)),
            )
            .filter(RoleAccess.fld_is_deleted.is_(False))
            .group_by(RoleAccess.fld_role_id)
            .order_by(RoleAccess.fld_created_at.desc())
        )
        total = q.count()
        rows = q.offset((page - 1) * page_size).limit(page_size).all()
        return rows, total

    def create_role(self, data: dict) -> RoleAccess:
        existing = self.db.query(RoleAccess).filter(RoleAccess.fld_role_name == data["fld_role_name"]).first()
        if existing:
            if existing.fld_is_deleted:
                # revive soft-deleted role to satisfy unique constraint
                for k, v in data.items():
                    setattr(existing, k, v)
                existing.fld_is_deleted = False
                existing.fld_is_active = True
                self.db.commit()
                self.db.refresh(existing)
                return existing
            raise ValueError("Role name already exists")
        role = RoleAccess(**data)
        self.db.add(role)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ValueError("Role name already exists")
        self.db.refresh(role)
        return role

    def get_role(self, role_id: UUID) -> RoleAccess | None:
        return (
            self.db.query(RoleAccess)
            .filter(RoleAccess.fld_role_id == role_id, RoleAccess.fld_is_deleted.is_(False))
            .first()
        )

    def update_role(self, role: RoleAccess, patch: dict) -> RoleAccess:
        if "fld_role_name" in patch and patch["fld_role_name"]:
            existing = (
                self.db.query(RoleAccess)
                .filter(
                    RoleAccess.fld_role_name == patch["fld_role_name"],
                    RoleAccess.fld_role_id != role.fld_role_id,
                    RoleAccess.fld_is_deleted.is_(False),
                )
                .first()
            )
            if existing:
                raise ValueError("Role name already exists")
        for k, v in patch.items():
            if v is None:
                continue
            setattr(role, k, v)
        self.db.commit()
        self.db.refresh(role)
        return role

    def delete_role(self, role: RoleAccess) -> None:
        if role.fld_role_name in {"Admin", "Manager", "Recruiter"}:
            raise ValueError("Cannot delete core system roles")
        count = (
            self.db.query(UserAccount)
            .filter(UserAccount.fld_role_id == role.fld_role_id, UserAccount.fld_is_deleted.is_(False))
            .count()
        )
        if count > 0:
            raise RuntimeError(str(count))
        role.fld_is_deleted = True
        role.fld_is_active = False
        self.db.commit()


def total_pages(total: int, page_size: int) -> int:
    return max(1, math.ceil(total / max(1, page_size)))

