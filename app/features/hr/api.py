from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.audit.service import AuditService
from app.features.hr.schemas import (
    ChecklistUpdateBody,
    OffboardingCreate,
    OffboardingList,
    OffboardingOut,
    OffboardingUpdate,
    OnboardingCreate,
    OnboardingList,
    OnboardingOut,
    OnboardingUpdate,
)
from app.features.hr.service import HRService
from app.shared.db import get_db

router = APIRouter()


# ──────────────── Onboarding ────────────────

@router.get("/onboarding", response_model=OnboardingList)
def list_onboarding(
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    svc = HRService(db)
    svc.seed_if_empty()
    items, total = svc.list_onboarding()
    return OnboardingList(items=items, total=total)


@router.post("/onboarding", response_model=OnboardingOut)
def create_onboarding(
    body: OnboardingCreate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    svc = HRService(db)
    record = svc.create_onboarding(body.model_dump())
    AuditService(db).write(
        actor_email=getattr(user, "email", ""),
        action="create",
        entity="onboarding",
        entity_id=str(record.id),
        before={},
        after=body.model_dump(),
    )
    return record


@router.get("/onboarding/{record_id}", response_model=OnboardingOut)
def get_onboarding(
    record_id: str,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    record = HRService(db).get_onboarding(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Onboarding record not found")
    return record


@router.patch("/onboarding/{record_id}", response_model=OnboardingOut)
def update_onboarding(
    record_id: str,
    body: OnboardingUpdate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    svc = HRService(db)
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    record = svc.update_onboarding(record_id, data)
    if not record:
        raise HTTPException(status_code=404, detail="Onboarding record not found")
    AuditService(db).write(
        actor_email=getattr(user, "email", ""),
        action="update",
        entity="onboarding",
        entity_id=record_id,
        before={},
        after=data,
    )
    return record


@router.delete("/onboarding/{record_id}")
def delete_onboarding(
    record_id: str,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    ok = HRService(db).delete_onboarding(record_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Onboarding record not found")
    AuditService(db).write(
        actor_email=getattr(user, "email", ""),
        action="delete",
        entity="onboarding",
        entity_id=record_id,
        before={},
        after={},
    )
    return {"ok": True}


@router.patch("/onboarding/{record_id}/checklist", response_model=OnboardingOut)
def update_onboarding_checklist(
    record_id: str,
    body: ChecklistUpdateBody,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    svc = HRService(db)
    record = svc.update_onboarding_checklist(record_id, [x.model_dump() for x in body.checklist_state])
    if not record:
        raise HTTPException(status_code=404, detail="Onboarding record not found")
    AuditService(db).write(
        actor_email=getattr(user, "email", ""),
        action="update",
        entity="onboarding_checklist",
        entity_id=record_id,
        before={},
        after={"checklist_state": [x.model_dump() for x in body.checklist_state]},
    )
    return record


# ──────────────── Offboarding ────────────────

@router.get("/offboarding", response_model=OffboardingList)
def list_offboarding(
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    svc = HRService(db)
    svc.seed_if_empty()
    items, total = svc.list_offboarding()
    return OffboardingList(items=items, total=total)


@router.post("/offboarding", response_model=OffboardingOut)
def create_offboarding(
    body: OffboardingCreate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    svc = HRService(db)
    record = svc.create_offboarding(body.model_dump())
    AuditService(db).write(
        actor_email=getattr(user, "email", ""),
        action="create",
        entity="offboarding",
        entity_id=str(record.id),
        before={},
        after=body.model_dump(),
    )
    return record


@router.get("/offboarding/{record_id}", response_model=OffboardingOut)
def get_offboarding(
    record_id: str,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    record = HRService(db).get_offboarding(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Offboarding record not found")
    return record


@router.patch("/offboarding/{record_id}", response_model=OffboardingOut)
def update_offboarding(
    record_id: str,
    body: OffboardingUpdate,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    svc = HRService(db)
    data = {k: v for k, v in body.model_dump().items() if v is not None}
    record = svc.update_offboarding(record_id, data)
    if not record:
        raise HTTPException(status_code=404, detail="Offboarding record not found")
    AuditService(db).write(
        actor_email=getattr(user, "email", ""),
        action="update",
        entity="offboarding",
        entity_id=record_id,
        before={},
        after=data,
    )
    return record


@router.delete("/offboarding/{record_id}")
def delete_offboarding(
    record_id: str,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    ok = HRService(db).delete_offboarding(record_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Offboarding record not found")
    AuditService(db).write(
        actor_email=getattr(user, "email", ""),
        action="delete",
        entity="offboarding",
        entity_id=record_id,
        before={},
        after={},
    )
    return {"ok": True}


@router.patch("/offboarding/{record_id}/checklist", response_model=OffboardingOut)
def update_offboarding_checklist(
    record_id: str,
    body: ChecklistUpdateBody,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "HR Manager", "Manager")),
):
    svc = HRService(db)
    record = svc.update_offboarding_checklist(record_id, [x.model_dump() for x in body.checklist_state])
    if not record:
        raise HTTPException(status_code=404, detail="Offboarding record not found")
    AuditService(db).write(
        actor_email=getattr(user, "email", ""),
        action="update",
        entity="offboarding_checklist",
        entity_id=record_id,
        before={},
        after={"checklist_state": [x.model_dump() for x in body.checklist_state]},
    )
    return record
