from __future__ import annotations

from typing import Any, Dict

import os
import secrets
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File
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

def _uploads_dir() -> Path:
    return Path(os.getcwd()) / "uploads"


def _public_url(request: Request, path: str | None) -> str | None:
    if not path:
        return None
    if path.startswith("/"):
        return str(request.base_url).rstrip("/") + path
    return path


@router.get("", response_model=SettingsConfig)
def get_settings(
    request: Request,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = SettingsService(db)
    config = svc.get_config()
    if config.logo_url:
        config.logo_url = _public_url(request, config.logo_url)
    return config


@router.put("", response_model=SettingsConfig)
def put_settings(
    request: Request,
    body: SettingsConfig,
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    svc = SettingsService(db)
    logo_val = body.logo_url or ""
    if logo_val.startswith("http"):
        from urllib.parse import urlparse
        parsed = urlparse(logo_val)
        body.logo_url = parsed.path

    # Audit settings changes (specifically team management)
    try:
        from app.features.audit.service import AuditService
        old_config = svc.get_config()
        if old_config.team_management != body.team_management:
            AuditService(db).write(
                actor_email=_user.fld_email,
                action="UPDATE_TEAM_MANAGEMENT",
                entity="settings",
                entity_id="global",
                before={"team_management": old_config.team_management},
                after={"team_management": body.team_management},
            )
    except Exception:
        pass

    config = svc.put_config(body)
    if config.logo_url:
        config.logo_url = _public_url(request, config.logo_url)
    return config


@router.post("/logo")
async def upload_branding_logo(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin")),
):
    filename = (file.filename or "").lower()
    ext = ""
    if filename.endswith(".png"):
        ext = ".png"
    elif filename.endswith(".jpg") or filename.endswith(".jpeg"):
        ext = ".jpg"
    elif filename.endswith(".webp"):
        ext = ".webp"
    elif filename.endswith(".svg"):
        ext = ".svg"
    else:
        ct = (file.content_type or "").lower()
        if ct == "image/png":
            ext = ".png"
        elif ct in ("image/jpeg", "image/jpg"):
            ext = ".jpg"
        elif ct == "image/webp":
            ext = ".webp"
        elif ct == "image/svg+xml":
            ext = ".svg"
        else:
            raise HTTPException(status_code=400, detail="Unsupported image type (use PNG/JPG/WebP/SVG)")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image too large (max 2MB)")

    target_dir = _uploads_dir() / "branding"
    target_dir.mkdir(parents=True, exist_ok=True)

    fname = f"logo_{secrets.token_hex(4)}{ext}"
    abs_path = target_dir / fname
    abs_path.write_bytes(content)

    logo_path = f"/uploads/branding/{fname}"
    svc = SettingsService(db)
    svc._upsert("logo_url", logo_path)
    db.commit()

    return {"logo_url": _public_url(request, logo_path)}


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
