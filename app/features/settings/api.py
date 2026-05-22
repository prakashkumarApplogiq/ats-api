from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.settings.schemas import (
    PipelineStageCreate,
    PipelineStageList,
    PipelineStageOut,
    PipelineStageUpdate,
    SettingsConfig,
    SmtpTestOut,
)
from app.features.settings.service import SettingsService
from app.shared.db import get_db

router = APIRouter()


# ── System config (key/value) ─────────────────────────────────────────────────

@router.get("", response_model=SettingsConfig)
def get_settings(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = SettingsService(db)
    return svc.get_config()


@router.put("", response_model=SettingsConfig)
def put_settings(
    body: SettingsConfig,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = SettingsService(db)
    return svc.put_config(body)


@router.post("/smtp/test", response_model=SmtpTestOut)
def test_smtp_settings(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    ok, message = SettingsService(db).test_smtp_connection()
    return SmtpTestOut(ok=ok, message=message)


# ── Global pipeline stages ────────────────────────────────────────────────────

@router.get("/pipeline-stages", response_model=PipelineStageList)
def list_pipeline_stages(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    svc = SettingsService(db)
    rows, total = svc.list_stages()
    return PipelineStageList(data=rows, total=total)


@router.post("/pipeline-stages", response_model=PipelineStageOut, status_code=status.HTTP_201_CREATED)
def create_pipeline_stage(
    body: PipelineStageCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = SettingsService(db)
    try:
        return svc.create_stage(body)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/pipeline-stages/{stage_id}", response_model=PipelineStageOut)
def update_pipeline_stage(
    stage_id: str,
    body: PipelineStageUpdate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = SettingsService(db)
    stage = svc.get_stage(stage_id)
    if not stage:
        raise HTTPException(status_code=404, detail="Pipeline stage not found")
    try:
        return svc.update_stage(stage, body)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/pipeline-stages/{stage_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pipeline_stage(
    stage_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = SettingsService(db)
    stage = svc.get_stage(stage_id)
    if not stage:
        raise HTTPException(status_code=404, detail="Pipeline stage not found")
    if stage.fld_is_mandatory:
        raise HTTPException(status_code=400, detail="Mandatory stages cannot be deleted")
    svc.delete_stage(stage)
    return None


# ── Notification preferences ──────────────────────────────────────────────────

@router.get("/notifications")
def get_notifications(
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
) -> Dict[str, Any]:
    return SettingsService(db).get_notifications()


@router.put("/notifications")
def put_notifications(
    body: Dict[str, Any],
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
) -> Dict[str, Any]:
    return SettingsService(db).put_notifications(body)
