from __future__ import annotations

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.features.auth.api import get_current_user
from app.features.users.models import UserAccount
from app.shared.db import get_db


def require_roles(*roles: str):
    def _dep(db: Session = Depends(get_db), user: UserAccount = Depends(get_current_user)) -> UserAccount:
        role_name = user.role.fld_role_name if user.role else ""
        base_role_type = user.role.fld_base_role_type if user.role else ""
        if roles and role_name not in roles and base_role_type not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
        return user

    return _dep


def require_admin():
    return require_roles("Admin")

