from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, inspect, text
from sqlalchemy.orm import Session

from app.core.security import require_admin
from app.features.auth.api import get_current_user
from app.features.candidates.models import Candidate
from app.features.common.models import Industry
from app.features.companies.models import Company
from app.features.jobs.models import Job
from app.features.users.models import City, Country, Department, State, UserAccount
from app.shared.db import engine, get_db


router = APIRouter()


class DepartmentIn(BaseModel):
    fld_department_name: str = Field(min_length=1, max_length=50)


class CountryIn(BaseModel):
    fld_country_name: str = Field(min_length=1, max_length=80)
    fld_country_code: str | None = Field(default=None, max_length=10)


class StateIn(BaseModel):
    fld_country_id: uuid.UUID
    fld_state_name: str = Field(min_length=1, max_length=80)
    fld_state_code: str | None = Field(default=None, max_length=20)


class CityIn(BaseModel):
    fld_city_name: str = Field(min_length=1, max_length=50)
    fld_state_id: uuid.UUID | None = None
    fld_state: str | None = Field(default=None, max_length=50)
    fld_country: str | None = Field(default=None, max_length=50)


class IndustryIn(BaseModel):
    fld_industry_name: str = Field(min_length=1, max_length=120)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _clean(value: str | None) -> str | None:
    raw = (value or "").strip()
    return raw or None


def _norm(value: str | None) -> str:
    return (value or "").strip().lower()


def _ensure_location_schema(db: Session) -> None:
    Country.__table__.create(bind=engine, checkfirst=True)
    State.__table__.create(bind=engine, checkfirst=True)

    columns = {c["name"] for c in inspect(engine).get_columns("tbl_cities")}
    if "fld_state_id" not in columns:
        col_type = "UUID" if engine.dialect.name == "postgresql" else "TEXT"
        db.execute(text(f"ALTER TABLE tbl_cities ADD COLUMN fld_state_id {col_type}"))
        db.commit()

    rows = (
        db.query(City)
        .filter(City.fld_is_deleted.is_(False), City.fld_state_id.is_(None))
        .all()
    )
    for city in rows:
        country_name = _clean(city.fld_country) or "Unknown"
        state_name = _clean(city.fld_state) or "Unknown"
        country = (
            db.query(Country)
            .filter(func.lower(Country.fld_country_name) == _norm(country_name), Country.fld_is_deleted.is_(False))
            .first()
        )
        if not country:
            country = Country(fld_country_name=country_name, fld_is_active=True, fld_is_deleted=False)
            db.add(country)
            db.flush()
        state = (
            db.query(State)
            .filter(
                State.fld_country_id == country.fld_country_id,
                func.lower(State.fld_state_name) == _norm(state_name),
                State.fld_is_deleted.is_(False),
            )
            .first()
        )
        if not state:
            state = State(
                fld_country_id=country.fld_country_id,
                fld_state_name=state_name,
                fld_is_active=True,
                fld_is_deleted=False,
            )
            db.add(state)
            db.flush()
        city.fld_state_id = state.fld_state_id
        city.fld_state = state.fld_state_name
        city.fld_country = country.fld_country_name
    if rows:
        db.commit()


def _country_out(row: Country) -> dict:
    return {
        "fld_country_id": row.fld_country_id,
        "fld_country_name": row.fld_country_name,
        "fld_country_code": row.fld_country_code,
    }


def _state_out(row: State) -> dict:
    return {
        "fld_state_id": row.fld_state_id,
        "fld_country_id": row.fld_country_id,
        "fld_state_name": row.fld_state_name,
        "fld_state_code": row.fld_state_code,
        "country_name": row.country.fld_country_name if row.country else None,
    }


def _city_out(row: City) -> dict:
    state = row.state
    country = state.country if state and state.country else None
    return {
        "fld_city_id": row.fld_city_id,
        "fld_city_name": row.fld_city_name,
        "fld_state_id": row.fld_state_id,
        "fld_state": state.fld_state_name if state else row.fld_state,
        "fld_country": country.fld_country_name if country else row.fld_country,
        "state_name": state.fld_state_name if state else row.fld_state,
        "country_name": country.fld_country_name if country else row.fld_country,
    }


@router.get("/departments")
def list_departments(db: Session = Depends(get_db), _=Depends(get_current_user)):
    items = (
        db.query(Department)
        .filter(Department.fld_is_active.is_(True), Department.fld_is_deleted.is_(False))
        .order_by(Department.fld_department_name.asc())
        .all()
    )
    return [{"fld_department_id": d.fld_department_id, "fld_department_name": d.fld_department_name} for d in items]


@router.post("/departments")
def create_department(body: DepartmentIn, db: Session = Depends(get_db), _=Depends(require_admin())):
    name = body.fld_department_name.strip()
    existing = (
        db.query(Department)
        .filter(func.lower(Department.fld_department_name) == name.lower(), Department.fld_is_deleted.is_(False))
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Department already exists")
    row = Department(fld_department_name=name, fld_is_active=True, fld_is_deleted=False)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"fld_department_id": row.fld_department_id, "fld_department_name": row.fld_department_name}


@router.put("/departments/{department_id}")
def update_department(department_id: uuid.UUID, body: DepartmentIn, db: Session = Depends(get_db), _=Depends(require_admin())):
    row = db.query(Department).filter(Department.fld_department_id == department_id, Department.fld_is_deleted.is_(False)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Department not found")
    name = body.fld_department_name.strip()
    duplicate = (
        db.query(Department)
        .filter(
            func.lower(Department.fld_department_name) == name.lower(),
            Department.fld_department_id != department_id,
            Department.fld_is_deleted.is_(False),
        )
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="Department already exists")
    row.fld_department_name = name
    row.fld_updated_at = _utcnow()
    db.commit()
    return {"fld_department_id": row.fld_department_id, "fld_department_name": row.fld_department_name}


@router.delete("/departments/{department_id}")
def delete_department(department_id: uuid.UUID, db: Session = Depends(get_db), _=Depends(require_admin())):
    row = db.query(Department).filter(Department.fld_department_id == department_id, Department.fld_is_deleted.is_(False)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Department not found")
    assigned = db.query(UserAccount).filter(UserAccount.fld_department_id == department_id, UserAccount.fld_is_deleted.is_(False)).first()
    if assigned:
        raise HTTPException(status_code=400, detail="Department is assigned and cannot be deleted")
    row.fld_is_deleted = True
    row.fld_is_active = False
    row.fld_updated_at = _utcnow()
    db.commit()
    return {"ok": True}


@router.get("/countries")
def list_countries(db: Session = Depends(get_db), _=Depends(get_current_user)):
    _ensure_location_schema(db)
    rows = (
        db.query(Country)
        .filter(Country.fld_is_active.is_(True), Country.fld_is_deleted.is_(False))
        .order_by(Country.fld_country_name.asc())
        .all()
    )
    return [_country_out(row) for row in rows]


@router.post("/countries")
def create_country(body: CountryIn, db: Session = Depends(get_db), _=Depends(require_admin())):
    _ensure_location_schema(db)
    name = body.fld_country_name.strip()
    duplicate = db.query(Country).filter(func.lower(Country.fld_country_name) == name.lower(), Country.fld_is_deleted.is_(False)).first()
    if duplicate:
        raise HTTPException(status_code=409, detail="Country already exists")
    row = Country(fld_country_name=name, fld_country_code=_clean(body.fld_country_code), fld_is_active=True, fld_is_deleted=False)
    db.add(row)
    db.commit()
    db.refresh(row)
    return _country_out(row)


@router.put("/countries/{country_id}")
def update_country(country_id: uuid.UUID, body: CountryIn, db: Session = Depends(get_db), _=Depends(require_admin())):
    _ensure_location_schema(db)
    row = db.query(Country).filter(Country.fld_country_id == country_id, Country.fld_is_deleted.is_(False)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Country not found")
    name = body.fld_country_name.strip()
    duplicate = (
        db.query(Country)
        .filter(func.lower(Country.fld_country_name) == name.lower(), Country.fld_country_id != country_id, Country.fld_is_deleted.is_(False))
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="Country already exists")
    row.fld_country_name = name
    row.fld_country_code = _clean(body.fld_country_code)
    row.fld_updated_at = _utcnow()
    db.commit()
    return _country_out(row)


@router.delete("/countries/{country_id}")
def delete_country(country_id: uuid.UUID, db: Session = Depends(get_db), _=Depends(require_admin())):
    _ensure_location_schema(db)
    row = db.query(Country).filter(Country.fld_country_id == country_id, Country.fld_is_deleted.is_(False)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Country not found")
    if db.query(State).filter(State.fld_country_id == country_id, State.fld_is_deleted.is_(False)).first():
        raise HTTPException(status_code=400, detail="Country has states and cannot be deleted")
    if db.query(Company).filter(func.lower(func.coalesce(Company.fld_country, "")) == row.fld_country_name.lower(), Company.fld_is_deleted.is_(False)).first():
        raise HTTPException(status_code=400, detail="Country is assigned and cannot be deleted")
    row.fld_is_deleted = True
    row.fld_is_active = False
    row.fld_updated_at = _utcnow()
    db.commit()
    return {"ok": True}


@router.get("/states")
def list_states(country_id: uuid.UUID | None = Query(default=None), db: Session = Depends(get_db), _=Depends(get_current_user)):
    _ensure_location_schema(db)
    q = db.query(State).join(Country, State.fld_country_id == Country.fld_country_id).filter(State.fld_is_active.is_(True), State.fld_is_deleted.is_(False))
    if country_id:
        q = q.filter(State.fld_country_id == country_id)
    return [_state_out(row) for row in q.order_by(Country.fld_country_name.asc(), State.fld_state_name.asc()).all()]


@router.post("/states")
def create_state(body: StateIn, db: Session = Depends(get_db), _=Depends(require_admin())):
    _ensure_location_schema(db)
    country = db.query(Country).filter(Country.fld_country_id == body.fld_country_id, Country.fld_is_deleted.is_(False)).first()
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    name = body.fld_state_name.strip()
    duplicate = db.query(State).filter(State.fld_country_id == body.fld_country_id, func.lower(State.fld_state_name) == name.lower(), State.fld_is_deleted.is_(False)).first()
    if duplicate:
        raise HTTPException(status_code=409, detail="State already exists for this country")
    row = State(fld_country_id=body.fld_country_id, fld_state_name=name, fld_state_code=_clean(body.fld_state_code), fld_is_active=True, fld_is_deleted=False)
    db.add(row)
    db.commit()
    db.refresh(row)
    return _state_out(row)


@router.put("/states/{state_id}")
def update_state(state_id: uuid.UUID, body: StateIn, db: Session = Depends(get_db), _=Depends(require_admin())):
    _ensure_location_schema(db)
    row = db.query(State).filter(State.fld_state_id == state_id, State.fld_is_deleted.is_(False)).first()
    if not row:
        raise HTTPException(status_code=404, detail="State not found")
    if not db.query(Country).filter(Country.fld_country_id == body.fld_country_id, Country.fld_is_deleted.is_(False)).first():
        raise HTTPException(status_code=404, detail="Country not found")
    name = body.fld_state_name.strip()
    duplicate = (
        db.query(State)
        .filter(State.fld_country_id == body.fld_country_id, func.lower(State.fld_state_name) == name.lower(), State.fld_state_id != state_id, State.fld_is_deleted.is_(False))
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="State already exists for this country")
    row.fld_country_id = body.fld_country_id
    row.fld_state_name = name
    row.fld_state_code = _clean(body.fld_state_code)
    row.fld_updated_at = _utcnow()
    db.commit()
    db.refresh(row)
    return _state_out(row)


@router.delete("/states/{state_id}")
def delete_state(state_id: uuid.UUID, db: Session = Depends(get_db), _=Depends(require_admin())):
    _ensure_location_schema(db)
    row = db.query(State).filter(State.fld_state_id == state_id, State.fld_is_deleted.is_(False)).first()
    if not row:
        raise HTTPException(status_code=404, detail="State not found")
    if db.query(City).filter(City.fld_state_id == state_id, City.fld_is_deleted.is_(False)).first():
        raise HTTPException(status_code=400, detail="State has cities and cannot be deleted")
    row.fld_is_deleted = True
    row.fld_is_active = False
    row.fld_updated_at = _utcnow()
    db.commit()
    return {"ok": True}


@router.get("/cities")
def list_cities(
    search: str | None = Query(default=None),
    state_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    _ensure_location_schema(db)
    q = db.query(City).filter(City.fld_is_active.is_(True), City.fld_is_deleted.is_(False))
    if state_id:
        q = q.filter(City.fld_state_id == state_id)
    if search:
        q = q.filter(City.fld_city_name.ilike(f"%{search}%"))
    return [_city_out(c) for c in q.order_by(City.fld_city_name.asc()).limit(200).all()]


@router.post("/cities")
def create_city(body: CityIn, db: Session = Depends(get_db), _=Depends(require_admin())):
    _ensure_location_schema(db)
    name = body.fld_city_name.strip()
    state: State | None = None
    if body.fld_state_id:
        state = db.query(State).filter(State.fld_state_id == body.fld_state_id, State.fld_is_deleted.is_(False)).first()
        if not state:
            raise HTTPException(status_code=404, detail="State not found")
    duplicate = (
        db.query(City)
        .filter(
            func.lower(City.fld_city_name) == name.lower(),
            City.fld_state_id == (state.fld_state_id if state else None),
            City.fld_is_deleted.is_(False),
        )
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="City already exists for this state")
    row = City(
        fld_city_name=name,
        fld_state_id=state.fld_state_id if state else None,
        fld_state=state.fld_state_name if state else _clean(body.fld_state),
        fld_country=state.country.fld_country_name if state and state.country else _clean(body.fld_country),
        fld_is_active=True,
        fld_is_deleted=False,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _city_out(row)


@router.put("/cities/{city_id}")
def update_city(city_id: uuid.UUID, body: CityIn, db: Session = Depends(get_db), _=Depends(require_admin())):
    _ensure_location_schema(db)
    row = db.query(City).filter(City.fld_city_id == city_id, City.fld_is_deleted.is_(False)).first()
    if not row:
        raise HTTPException(status_code=404, detail="City not found")
    name = body.fld_city_name.strip()
    state = None
    if body.fld_state_id:
        state = db.query(State).filter(State.fld_state_id == body.fld_state_id, State.fld_is_deleted.is_(False)).first()
        if not state:
            raise HTTPException(status_code=404, detail="State not found")
    duplicate = (
        db.query(City)
        .filter(func.lower(City.fld_city_name) == name.lower(), City.fld_state_id == (state.fld_state_id if state else None), City.fld_city_id != city_id, City.fld_is_deleted.is_(False))
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="City already exists for this state")
    row.fld_city_name = name
    row.fld_state_id = state.fld_state_id if state else None
    row.fld_state = state.fld_state_name if state else _clean(body.fld_state)
    row.fld_country = state.country.fld_country_name if state and state.country else _clean(body.fld_country)
    row.fld_updated_at = _utcnow()
    db.commit()
    db.refresh(row)
    return _city_out(row)


@router.delete("/cities/{city_id}")
def delete_city(city_id: uuid.UUID, db: Session = Depends(get_db), _=Depends(require_admin())):
    _ensure_location_schema(db)
    row = db.query(City).filter(City.fld_city_id == city_id, City.fld_is_deleted.is_(False)).first()
    if not row:
        raise HTTPException(status_code=404, detail="City not found")
    city_name = row.fld_city_name.lower()
    assigned = db.query(UserAccount).filter(UserAccount.fld_city_id == city_id, UserAccount.fld_is_deleted.is_(False)).first()
    assigned = assigned or db.query(Candidate).filter(
        Candidate.fld_is_deleted.is_(False),
        (
            (func.lower(func.coalesce(Candidate.fld_current_location, "")) == city_name)
            | (func.lower(func.coalesce(Candidate.fld_preferred_location, "")) == city_name)
        ),
    ).first()
    assigned = assigned or db.query(Job).filter(Job.fld_is_deleted.is_(False), func.lower(func.coalesce(Job.fld_location, "")) == city_name).first()
    assigned = assigned or db.query(Company).filter(Company.fld_is_deleted.is_(False), func.lower(func.coalesce(Company.fld_city, "")) == city_name).first()
    if assigned:
        raise HTTPException(status_code=400, detail="City is assigned and cannot be deleted")
    row.fld_is_deleted = True
    row.fld_is_active = False
    row.fld_updated_at = _utcnow()
    db.commit()
    return {"ok": True}


@router.get("/industries")
def list_industries(search: str | None = Query(default=None), db: Session = Depends(get_db), _=Depends(get_current_user)):
    q = db.query(Industry).filter(Industry.fld_is_active.is_(True), Industry.fld_is_deleted.is_(False))
    if search:
        q = q.filter(Industry.fld_name.ilike(f"%{search}%"))
    items = q.order_by(Industry.fld_name.asc()).limit(200).all()
    return [{"fld_industry_id": str(x.fld_id), "fld_industry_name": x.fld_name} for x in items]


@router.post("/industries")
def create_industry(body: IndustryIn, db: Session = Depends(get_db), _=Depends(require_admin())):
    name = body.fld_industry_name.strip()
    duplicate = (
        db.query(Industry)
        .filter(func.lower(Industry.fld_name) == name.lower(), Industry.fld_is_deleted.is_(False))
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="Industry already exists")
    row = Industry(fld_name=name, fld_is_active=True, fld_is_deleted=False)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"fld_industry_id": str(row.fld_id), "fld_industry_name": row.fld_name}


@router.put("/industries/{industry_id}")
def update_industry(
    industry_id: uuid.UUID, body: IndustryIn, db: Session = Depends(get_db), _=Depends(require_admin())
):
    row = (
        db.query(Industry)
        .filter(Industry.fld_id == industry_id, Industry.fld_is_deleted.is_(False))
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Industry not found")
    name = body.fld_industry_name.strip()
    duplicate = (
        db.query(Industry)
        .filter(
            func.lower(Industry.fld_name) == name.lower(),
            Industry.fld_id != industry_id,
            Industry.fld_is_deleted.is_(False),
        )
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="Industry already exists")
    row.fld_name = name
    row.fld_updated_at = _utcnow()
    db.commit()
    db.refresh(row)
    return {"fld_industry_id": str(row.fld_id), "fld_industry_name": row.fld_name}


@router.delete("/industries/{industry_id}")
def delete_industry(industry_id: uuid.UUID, db: Session = Depends(get_db), _=Depends(require_admin())):
    row = (
        db.query(Industry)
        .filter(Industry.fld_id == industry_id, Industry.fld_is_deleted.is_(False))
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Industry not found")
    # If/when Industry is referenced by other entities, add assignment checks here.
    row.fld_is_deleted = True
    row.fld_is_active = False
    row.fld_updated_at = _utcnow()
    db.commit()
    return {"ok": True}


def _total_pages(total: int, page_size: int) -> int:
    if page_size <= 0:
        return 1
    return max(1, (int(total) + int(page_size) - 1) // int(page_size))


def _normalize_sort(sort_order: str | None) -> str:
    so = (sort_order or "asc").strip().lower()
    return so if so in {"asc", "desc"} else "asc"


@router.get("/admin/departments")
def admin_list_departments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    sort_by: str = Query("fld_department_name"),
    sort_order: str = Query("asc"),
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    q = db.query(Department).filter(Department.fld_is_deleted.is_(False))
    if is_active is not None:
        q = q.filter(Department.fld_is_active.is_(is_active))
    if search:
        q = q.filter(Department.fld_department_name.ilike(f"%{search}%"))

    sort_order = _normalize_sort(sort_order)
    sort_col = Department.fld_department_name if sort_by == "fld_department_name" else Department.fld_department_name
    q = q.order_by(sort_col.asc() if sort_order == "asc" else sort_col.desc())

    total = q.order_by(None).with_entities(func.count(Department.fld_department_id)).scalar() or 0
    rows = q.offset((page - 1) * page_size).limit(page_size).all()
    return {
        "data": [{"fld_department_id": d.fld_department_id, "fld_department_name": d.fld_department_name} for d in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": _total_pages(total, page_size),
    }


@router.get("/admin/countries")
def admin_list_countries(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    sort_by: str = Query("fld_country_name"),
    sort_order: str = Query("asc"),
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    _ensure_location_schema(db)
    q = db.query(Country).filter(Country.fld_is_deleted.is_(False))
    if is_active is not None:
        q = q.filter(Country.fld_is_active.is_(is_active))
    if search:
        q = q.filter(Country.fld_country_name.ilike(f"%{search}%"))

    sort_order = _normalize_sort(sort_order)
    if sort_by == "fld_country_code":
        sort_col = Country.fld_country_code
    else:
        sort_col = Country.fld_country_name
    q = q.order_by(sort_col.asc() if sort_order == "asc" else sort_col.desc())

    total = q.order_by(None).with_entities(func.count(Country.fld_country_id)).scalar() or 0
    rows = q.offset((page - 1) * page_size).limit(page_size).all()
    return {
        "data": [_country_out(row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": _total_pages(total, page_size),
    }


@router.get("/admin/states")
def admin_list_states(
    country_id: uuid.UUID | None = Query(default=None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    sort_by: str = Query("fld_state_name"),
    sort_order: str = Query("asc"),
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    _ensure_location_schema(db)
    q = (
        db.query(State)
        .join(Country, State.fld_country_id == Country.fld_country_id)
        .filter(State.fld_is_deleted.is_(False))
    )
    if is_active is not None:
        q = q.filter(State.fld_is_active.is_(is_active))
    if country_id:
        q = q.filter(State.fld_country_id == country_id)
    if search:
        q = q.filter(State.fld_state_name.ilike(f"%{search}%"))

    sort_order = _normalize_sort(sort_order)
    if sort_by == "country_name":
        sort_col = Country.fld_country_name
    elif sort_by == "fld_state_code":
        sort_col = State.fld_state_code
    else:
        sort_col = State.fld_state_name
    q = q.order_by(sort_col.asc() if sort_order == "asc" else sort_col.desc())

    total = q.order_by(None).with_entities(func.count(State.fld_state_id)).scalar() or 0
    rows = q.offset((page - 1) * page_size).limit(page_size).all()
    return {
        "data": [_state_out(row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": _total_pages(total, page_size),
    }


@router.get("/admin/cities")
def admin_list_cities(
    state_id: uuid.UUID | None = Query(default=None),
    country_id: uuid.UUID | None = Query(default=None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    sort_by: str = Query("fld_city_name"),
    sort_order: str = Query("asc"),
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    _ensure_location_schema(db)
    q = (
        db.query(City)
        .outerjoin(State, City.fld_state_id == State.fld_state_id)
        .outerjoin(Country, State.fld_country_id == Country.fld_country_id)
        .filter(City.fld_is_deleted.is_(False))
    )
    if is_active is not None:
        q = q.filter(City.fld_is_active.is_(is_active))
    if state_id:
        q = q.filter(City.fld_state_id == state_id)
    if country_id:
        q = q.filter(State.fld_country_id == country_id)
    if search:
        q = q.filter(City.fld_city_name.ilike(f"%{search}%"))

    sort_order = _normalize_sort(sort_order)
    if sort_by == "state_name":
        sort_col = State.fld_state_name
    elif sort_by == "country_name":
        sort_col = Country.fld_country_name
    else:
        sort_col = City.fld_city_name
    q = q.order_by(sort_col.asc() if sort_order == "asc" else sort_col.desc())

    total = q.order_by(None).with_entities(func.count(City.fld_city_id)).scalar() or 0
    rows = q.offset((page - 1) * page_size).limit(page_size).all()
    return {
        "data": [_city_out(row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": _total_pages(total, page_size),
    }


@router.get("/admin/industries")
def admin_list_industries(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    sort_by: str = Query("fld_industry_name"),
    sort_order: str = Query("asc"),
    db: Session = Depends(get_db),
    _=Depends(require_admin()),
):
    q = db.query(Industry).filter(Industry.fld_is_deleted.is_(False))
    if is_active is not None:
        q = q.filter(Industry.fld_is_active.is_(is_active))
    if search:
        q = q.filter(Industry.fld_name.ilike(f"%{search}%"))

    sort_order = _normalize_sort(sort_order)
    sort_col = Industry.fld_name if sort_by in {"fld_industry_name", "fld_name"} else Industry.fld_name
    q = q.order_by(sort_col.asc() if sort_order == "asc" else sort_col.desc())

    total = q.order_by(None).with_entities(func.count(Industry.fld_id)).scalar() or 0
    rows = q.offset((page - 1) * page_size).limit(page_size).all()
    return {
        "data": [{"fld_industry_id": str(x.fld_id), "fld_industry_name": x.fld_name} for x in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": _total_pages(total, page_size),
    }
