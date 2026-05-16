from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.features.auth.api import get_current_user
from app.features.common.models import Industry
from app.features.users.models import City, Department
from app.shared.db import get_db


router = APIRouter()


@router.get("/departments")
def list_departments(db: Session = Depends(get_db), _=Depends(get_current_user)):
    items = (
        db.query(Department)
        .filter(Department.fld_is_active.is_(True), Department.fld_is_deleted.is_(False))
        .order_by(Department.fld_department_name.asc())
        .all()
    )
    return [
        {"fld_department_id": d.fld_department_id, "fld_department_name": d.fld_department_name}
        for d in items
    ]


@router.get("/cities")
def list_cities(
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    q = db.query(City).filter(City.fld_is_active.is_(True), City.fld_is_deleted.is_(False))
    if search:
        q = q.filter(City.fld_city_name.ilike(f"%{search}%"))
    items = q.order_by(City.fld_city_name.asc()).limit(100).all()
    return [{"fld_city_id": c.fld_city_id, "fld_city_name": c.fld_city_name} for c in items]


@router.get("/industries")
def list_industries(
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    q = db.query(Industry).filter(Industry.fld_is_active.is_(True), Industry.fld_is_deleted.is_(False))
    if search:
        q = q.filter(Industry.fld_name.ilike(f"%{search}%"))
    items = q.order_by(Industry.fld_name.asc()).limit(200).all()
    return [{"fld_industry_id": str(x.fld_id), "fld_industry_name": x.fld_name} for x in items]

